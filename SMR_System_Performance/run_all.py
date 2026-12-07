"""Run the SMR-referenced dispatch study and regenerate CSVs and figures.

Run from any working directory: python /path/to/SMR_System_Performance/run_all.py
"""
from datetime import datetime, timezone
import json
import platform
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.axes_grid1.inset_locator import inset_axes, mark_inset

import config as cfg
from smr_model import make_demand_profile, load_following, metrics, thermal_from_electrical

for folder in (cfg.DATA_DIR, cfg.CSV_DIR, cfg.FIG_DIR):
    folder.mkdir(parents=True, exist_ok=True)
P = cfg.P_E_RATED


def run_case(target, p_min_frac, ramp_frac):
    ramp = ramp_frac * P  # MW/min
    p = load_following(target, p_min_frac * P, P, ramp, ramp, dt=cfg.DT_MIN)
    return p, metrics(p, target, p_rated=P, dt=cfg.DT_MIN, p_min=p_min_frac * P)


def save_figure(name):
    plt.tight_layout()
    plt.savefig(cfg.FIG_DIR / name, dpi=220, bbox_inches="tight")
    plt.close()


def check_trajectory(name, p, pmin, ramp):
    tol = 1e-8
    if not (np.all(np.isfinite(p)) and np.all(p >= pmin - tol) and np.all(p <= P + tol)):
        raise RuntimeError(f"Output-bound check failed for {name}.")
    if len(p) > 1 and np.max(np.abs(np.diff(p))) > ramp * cfg.DT_MIN + tol:
        raise RuntimeError(f"Ramp-compliance check failed for {name}.")


# Demand input and baseline scenarios.
demand = make_demand_profile()
demand.to_csv(cfg.DATA_DIR / "demand_profile.csv", index=False)
hour = demand["hour"].to_numpy()
target = demand["target_MW"].to_numpy()
p_base = np.full(cfg.N_STEPS, P)
m_base = metrics(p_base, target, p_rated=P, dt=cfg.DT_MIN, p_min=0)
case_out, case_metrics = {}, {}
for key, case in cfg.CASES.items():
    case_out[key], case_metrics[key] = run_case(target, case["p_min_frac"], case["ramp_frac"])
    check_trajectory(key, case_out[key], case["p_min_frac"] * P, case["ramp_frac"] * P)

# Result summary and trajectories.
rows = {"S1 Constant baseload": m_base}
for key, result in case_metrics.items():
    case = cfg.CASES[key]
    rows[f"S3/S4 Case {key} (min {case['p_min_frac']:.0%}, ramp {case['ramp_frac']:.0%}/min)"] = result
pd.DataFrame(rows).T.round(4).to_csv(cfg.CSV_DIR / "results_table.csv")
trajectory_data = {"minute": demand["minute"], "hour": hour, "target_MW": target, "baseload_MW": p_base}
trajectory_data.update({f"case_{key}_MW": values for key, values in case_out.items()})
pd.DataFrame(trajectory_data).to_csv(cfg.CSV_DIR / "trajectories.csv", index=False)

# Sensitivity grid.
mins, ramps = [0.50, 0.40, 0.30], [0.005, 0.01, 0.02, 0.05]
grid_rows = []
for pmin_frac in mins:
    for ramp_frac in ramps:
        output, result = run_case(target, pmin_frac, ramp_frac)
        check_trajectory(f"sensitivity_{pmin_frac}_{ramp_frac}", output, pmin_frac * P, ramp_frac * P)
        grid_rows.append({"p_min_frac": pmin_frac, "ramp_frac_per_min": ramp_frac,
                          "RMSE_MW": result["RMSE_MW"], "MAE_MW": result["MAE_MW"],
                          "Capacity_factor_%": result["Capacity_factor_%"], "Energy_MWh": result["Energy_MWh"]})
grid = pd.DataFrame(grid_rows)
grid.to_csv(cfg.CSV_DIR / "sensitivity_grid.csv", index=False, float_format="%.6f")

# Figure 1: constant-ratio conversion relationship (not an efficiency curve).
pe = np.linspace(0, P, 50)
plt.figure(figsize=(6.5, 4.2))
plt.plot(pe, thermal_from_electrical(pe), linewidth=2)
plt.xlabel("Net electrical output (MWe)"); plt.ylabel("Thermal power (MWth)")
plt.title(f"Fig. 1. Constant-ratio conversion approximation (η₀ = {cfg.ETA0:.4f})")
plt.grid(alpha=.3); save_figure("fig1_conversion.png")

# Figure 2: synthetic target profile.
plt.figure(figsize=(8, 4.2))
plt.plot(hour, target, linewidth=1.8)
plt.xlabel("Time (h)"); plt.ylabel("Requested electrical output (MWe)")
plt.title("Fig. 2. Synthetic 24-hour target profile (illustrative)")
plt.xlim(0, 24); plt.grid(alpha=.3); save_figure("fig2_target_profile.png")

# Figure 3: baseload and Case B.
plt.figure(figsize=(8, 4.2))
plt.plot(hour, target, "k--", linewidth=1.5, label="Synthetic target")
plt.plot(hour, p_base, label="Constant baseload")
plt.plot(hour, case_out[cfg.BASELINE_CASE], label=f"Load-following (Case {cfg.BASELINE_CASE})")
plt.xlabel("Time (h)"); plt.ylabel("Net electrical output (MWe)")
plt.title("Fig. 3. Constant-output and load-following strategies")
plt.legend(); plt.grid(alpha=.3); plt.xlim(0, 24); save_figure("fig3_baseload_vs_loadfollowing.png")

# Figure 4: ramp sensitivity plus evening-ramp inset.
fig, ax = plt.subplots(figsize=(8.5, 4.8))
ax.plot(hour, target, "k--", label="Synthetic target", linewidth=1.5)
ramp_curves = {}
for ramp_frac, style in zip(ramps, [":", "-.", "--", "-"]):
    output, _ = run_case(target, 0.30, ramp_frac)
    ramp_curves[ramp_frac] = output
    ax.plot(hour, output, linestyle=style, label=f"{ramp_frac:.1%}/min ({ramp_frac*P:.1f} MW/min)")
ax.set_xlabel("Time (h)"); ax.set_ylabel("Net electrical output (MWe)")
ax.set_title("Fig. 4. Ramp-rate sensitivity (minimum output = 30%)")
ax.set_xlim(0, 24); ax.grid(alpha=.3); ax.legend(fontsize=8, ncol=2)
axins = inset_axes(ax, width="43%", height="43%", loc="lower right", borderpad=1.5)
mask = (hour >= 17.5) & (hour <= 20.5)
axins.plot(hour[mask], target[mask], "k--", linewidth=1.2)
for ramp_frac, style in zip(ramps, [":", "-.", "--", "-"]):
    axins.plot(hour[mask], ramp_curves[ramp_frac][mask], linestyle=style, linewidth=1.2)
axins.set_xlim(17.5, 20.5); axins.grid(alpha=.25); axins.set_title("Evening ramp", fontsize=8)
mark_inset(ax, axins, loc1=2, loc2=4, fc="none", ec="0.5", linewidth=.7)
fig.subplots_adjust(left=.10, right=.97, top=.88, bottom=.12); fig.savefig(cfg.FIG_DIR / "fig4_ramp_effect.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# Figure 5: minimum-output effect, with trough inset and explicit bound lines.
fig, ax = plt.subplots(figsize=(8.5, 4.8))
ax.plot(hour, target, "k--", linewidth=1.5, label="Synthetic target")
min_curves = {}
for pmin_frac, style in zip([0.50, 0.40, 0.30], [":", "-.", "-"]):
    output, _ = run_case(target, pmin_frac, 0.05)
    min_curves[pmin_frac] = output
    ax.plot(hour, output, linestyle=style, label=f"Minimum output {pmin_frac:.0%}")
ax.set_xlabel("Time (h)"); ax.set_ylabel("Net electrical output (MWe)")
ax.set_title("Fig. 5. Minimum-output sensitivity (ramp rate = 5% rated/min)")
ax.set_xlim(0, 24); ax.grid(alpha=.3); ax.legend(fontsize=8)
axins = inset_axes(ax, width="43%", height="43%", loc="lower right", borderpad=1.5)
mask = (hour >= 0) & (hour <= 7)
axins.plot(hour[mask], target[mask], "k--", linewidth=1.2)
for pmin_frac, style in zip([0.50, 0.40, 0.30], [":", "-.", "-"]):
    axins.plot(hour[mask], min_curves[pmin_frac][mask], linestyle=style, linewidth=1.2)
    axins.axhline(pmin_frac * P, linestyle=style, linewidth=.7, alpha=.7)
axins.set_xlim(0, 7); axins.set_ylim(80, 165); axins.grid(alpha=.25); axins.set_title("Overnight trough and bounds", fontsize=8)
fig.subplots_adjust(left=.10, right=.97, top=.88, bottom=.12); fig.savefig(cfg.FIG_DIR / "fig5_min_output_effect.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# Figure 6: capacity factor.
labels = ["Baseload"] + [f"Case {key}" for key in cfg.CASES]
cfs = [m_base["Capacity_factor_%"]] + [case_metrics[key]["Capacity_factor_%"] for key in cfg.CASES]
plt.figure(figsize=(6.5, 4.2)); bars = plt.bar(labels, cfs)
for bar, value in zip(bars, cfs):
    plt.text(bar.get_x() + bar.get_width()/2, value + 1, f"{value:.1f}%", ha="center")
plt.ylabel("Capacity factor (%)"); plt.ylim(0, 110)
plt.title("Fig. 6. Capacity factor by operating strategy")
save_figure("fig6_capacity_factor.png")

# Figure 7: sensitivity heatmaps.
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
for axis, column, title in zip(axes, ["RMSE_MW", "Capacity_factor_%"], ["Tracking RMSE (MWe)", "Capacity factor (%)"]):
    matrix = grid.pivot(index="p_min_frac", columns="ramp_frac_per_min", values=column).loc[mins]
    image = axis.imshow(matrix.values, cmap="viridis", aspect="auto")
    fig.colorbar(image, ax=axis)
    axis.set_xticks(range(len(ramps))); axis.set_xticklabels([f"{r:.1%}" for r in ramps])
    axis.set_yticks(range(len(mins))); axis.set_yticklabels([f"{m:.0%}" for m in mins])
    axis.set_xlabel("Ramp rate (% rated/min)"); axis.set_ylabel("Minimum output (% rated)")
    axis.set_title(title)
    for i in range(len(mins)):
        for j in range(len(ramps)):
            axis.text(j, i, f"{matrix.values[i, j]:.1f}", ha="center", va="center", color="white", fontsize=8)
fig.suptitle("Fig. 7. Sensitivity to illustrative operating constraints")
fig.tight_layout(); fig.savefig(cfg.FIG_DIR / "fig7_sensitivity.png", dpi=220, bbox_inches="tight"); plt.close(fig)

# Machine-readable provenance for each run.
metadata = {
    "run_timestamp_utc": datetime.now(timezone.utc).isoformat(),
    "python_version": sys.version.split()[0],
    "platform": platform.platform(),
    "numpy_version": np.__version__,
    "pandas_version": pd.__version__,
    "matplotlib_version": matplotlib.__version__,
    "rated_electrical_power_MWe_net": cfg.P_E_RATED,
    "rated_thermal_power_MWth": cfg.P_TH_RATED,
    "conversion_ratio_derived": cfg.ETA0,
    "time_step_minutes": cfg.DT_MIN,
    "duration_hours": cfg.HOURS,
    "profile": "synthetic_model_generated_24h_target",
    "scenario_cases": cfg.CASES,
    "model_scope": "simplified_system_level_dispatch_not_plant_validation",
}
(cfg.CSV_DIR / "run_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

# Output integrity checks.
expected_rows = cfg.N_STEPS
trajectories = pd.read_csv(cfg.CSV_DIR / "trajectories.csv")
if len(trajectories) != expected_rows or not np.isfinite(trajectories.select_dtypes(include=[np.number])).all().all():
    raise RuntimeError("Trajectory CSV integrity check failed.")
if len(grid) != len(mins) * len(ramps):
    raise RuntimeError("Sensitivity-grid row-count check failed.")
print(pd.DataFrame(rows).T[["Energy_MWh", "Avg_output_MW", "Capacity_factor_%", "MAE_MW", "RMSE_MW",
                            "Max_abs_error_MW", "Max_ramp_up_MW_per_min", "Hours_at_min"]].round(3))
print(f"\nCompleted: {expected_rows} time steps; 3 cases; 7 figures; metadata saved.")
