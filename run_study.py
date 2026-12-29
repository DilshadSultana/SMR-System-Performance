"""Run the reproducible v1.2.0 synthetic study and write tables/figures.

python run_study.py
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
import platform
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from smr_dispatch import __version__, config as cfg
from smr_dispatch.dispatch import (
    constraint_report, constraint_report_piecewise, load_following, load_following_piecewise, metrics,
    part_load_thermal_input, required_ramp, required_ramp_asymmetric,
)
from smr_dispatch.profiles import BUILTIN

P = cfg.P_E_RATED
COLORS = {"A": "#c0392b", "B": "#e08e0b", "C": "#2e86c1", "R": "#6c3483", "BWRX-J": "#148f77"}
LABEL = {"A": "A (50%, 1%/min)", "B": "B (40%, 2%/min)",
         "C": "C (30%, 5%/min)", "R": "R (50%, 0.5%/min)",
         "BWRX-J": "Rev J CRD bands (50-90: 0.5%; 90-100: 2%)"}
PROFILE_TITLE = {"P1_evening_peak": "P1 synthetic evening peak", "P2_duck_curve": "P2 synthetic duck curve"}

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "figure.dpi": 110})


def simulate_constant(target, p_min_frac, ramp_frac, dt=cfg.DT_MIN, p0=None):
    pmin = p_min_frac * P
    ramp = ramp_frac * P
    p = load_following(target, pmin, P, ramp, ramp, dt=dt, p0=p0)
    row = metrics(p, target, P, dt, pmin)
    row.update(constraint_report(p, target, pmin, P, ramp, ramp, dt))
    return p, row


def simulate_bwrx_j(target, dt=cfg.DT_MIN, p0=None, pmin_frac=cfg.BWRX_J_MIN_FRAC,
                    low_rate=0.005, high_rate=0.020):
    pmin = pmin_frac * P
    bands = ((0.50, 0.90, low_rate), (0.90, 1.00, high_rate))
    p = load_following_piecewise(target, pmin, P, bands, dt=dt, p0=p0, p_rated=P)
    row = metrics(p, target, P, dt, pmin)
    row.update(constraint_report_piecewise(p, target, pmin, P, dt))
    return p, row, bands


def check_piecewise_bounds(label, p, pmin_frac, bands, dt=cfg.DT_MIN):
    tol = 1e-7
    if not np.all(np.isfinite(p)) or p.min() < pmin_frac * P - tol or p.max() > P + tol:
        raise RuntimeError(f"output bounds violated in {label}")
    spec = [(lo * P, hi * P, rate * P) for lo, hi, rate in bands]
    for before, after in zip(p[:-1], p[1:]):
        if after > before + tol:
            band = next((b for b in spec if b[0] - tol <= before < b[1] - tol), None)
            if band is None:
                raise RuntimeError(f"up-ramp band not found in {label}")
            # Allow a crossing of a rate boundary by integrating each band.
            from smr_dispatch.dispatch import piecewise_step
            allowed = piecewise_step(before, P, dt, bands, P, "up")
            if after > allowed + tol:
                raise RuntimeError(f"up-ramp envelope violated in {label}")
        elif after < before - tol:
            from smr_dispatch.dispatch import piecewise_step
            allowed = piecewise_step(before, pmin_frac * P, dt, bands, P, "down")
            if after < allowed - tol:
                raise RuntimeError(f"down-ramp envelope violated in {label}")


def run_profiles():
    frames, rows, trajectories, profile_summary = {}, [], {}, []
    for name, build in BUILTIN.items():
        frame = build()
        frames[name] = frame
        frame.to_csv(cfg.DATA_DIR / f"profile_{name}.csv", index=False, float_format="%.8f")
        target = frame["target_MW"].to_numpy()
        trajectories[name] = {"minute": frame["minute"].to_numpy(), "hour": frame["hour"].to_numpy(),
                              "target_MW": target}
        baseline = np.full(target.size, P)
        rows.append({"Profile": name, "Case": "Baseload", "Basis": "constant 300 MWe comparator",
                     **metrics(baseline, target, P, cfg.DT_MIN, 0.0)})
        for key, case in cfg.CASES.items():
            p, row = simulate_constant(target, case["p_min_frac"], case["ramp_frac"])
            if np.max(np.abs(np.diff(p))) > case["ramp_frac"] * P * cfg.DT_MIN + 1e-7:
                raise RuntimeError(f"constant-ramp invariant failed for {name}/{key}")
            trajectories[name][f"case_{key}_MW"] = p
            rows.append({"Profile": name, "Case": key, "Basis": case["basis"],
                         "P_min_frac": case["p_min_frac"], "Ramp_frac_per_min": case["ramp_frac"], **row})
        p, row, bands = simulate_bwrx_j(target)
        check_piecewise_bounds(f"{name}/BWRX-J", p, cfg.BWRX_J_MIN_FRAC, bands)
        trajectories[name]["case_BWRX_J_MW"] = p
        rows.append({"Profile": name, "Case": "BWRX-J", "Basis": cfg.BWRX_J_BASIS,
                     "P_min_frac": cfg.BWRX_J_MIN_FRAC,
                     "Ramp_low_band_frac_per_min": 0.005,
                     "Ramp_high_band_frac_per_min": 0.020, **row})
        profile_summary.append({"Profile": name,
                                "Required_ramp_symmetric_MW_per_min": required_ramp(target, 0.0, P),
                                **required_ramp_asymmetric(target, 0.0, P),
                                "Max_target_MW": float(target.max()),
                                "Min_target_MW": float(target.min())})
        pd.DataFrame(trajectories[name]).to_csv(
            cfg.CSV_DIR / f"trajectories_{name.split('_')[0]}.csv", index=False, float_format="%.8f")

    result_table = pd.DataFrame(rows)
    result_table.round(6).to_csv(cfg.CSV_DIR / "results_table.csv", index=False)
    pd.DataFrame(profile_summary).to_csv(cfg.CSV_DIR / "profile_diagnostics.csv", index=False)
    return frames, result_table, trajectories


def run_factorial(target):
    floor_rows = []
    for minimum in cfg.FACTORIAL_MIN_FRACS:
        p, row = simulate_constant(target, minimum, cfg.FACTORIAL_FIXED_RAMP_FRAC)
        floor_rows.append({"Experiment": "minimum-output sweep", "P_min_frac": minimum,
                           "Ramp_frac_per_min": cfg.FACTORIAL_FIXED_RAMP_FRAC, **row})
    ramp_rows = []
    for ramp in cfg.FACTORIAL_RAMP_FRACS:
        p, row = simulate_constant(target, cfg.FACTORIAL_FIXED_MIN_FRAC, ramp)
        ramp_rows.append({"Experiment": "ramp-rate sweep", "P_min_frac": cfg.FACTORIAL_FIXED_MIN_FRAC,
                          "Ramp_frac_per_min": ramp, **row})
    df = pd.DataFrame(floor_rows + ramp_rows)
    df.to_csv(cfg.CSV_DIR / "controlled_factorial_comparisons.csv", index=False, float_format="%.8f")
    return df


def run_initial_conditions(target):
    rows = []
    for p0_frac in (0.50, 0.75, 1.00):
        p, row, bands = simulate_bwrx_j(target, p0=p0_frac * P)
        rows.append({"Initial_output_frac": p0_frac, "Initial_output_MW": p0_frac * P,
                     **row})
    df = pd.DataFrame(rows)
    df.to_csv(cfg.CSV_DIR / "initial_condition_sensitivity.csv", index=False, float_format="%.8f")
    return df


def run_parameter_envelope(target):
    rows = []
    for pmin in cfg.UNCERTAINTY_MIN_FRACS:
        for low in cfg.UNCERTAINTY_LOW_BAND_RATES:
            for high in cfg.UNCERTAINTY_HIGH_BAND_RATES:
                p, row, bands = simulate_bwrx_j(target, pmin_frac=pmin,
                                                 low_rate=low, high_rate=high)
                rows.append({"P_min_frac": pmin, "Low_band_ramp_frac_per_min": low,
                             "High_band_ramp_frac_per_min": high, **row})
    df = pd.DataFrame(rows)
    df.to_csv(cfg.CSV_DIR / "parameter_envelope_sensitivity.csv", index=False, float_format="%.8f")
    summary = df[["RMSE_MW", "Target_shortfall_MWh", "Target_overproduction_MWh", "Energy_MWh"]].agg(
        ["min", "median", "max"]).T.reset_index(names="Metric")
    summary.to_csv(cfg.CSV_DIR / "parameter_envelope_summary.csv", index=False, float_format="%.8f")
    return df, summary


def run_directional_sensitivity(target):
    """Vary one direction of the detailed two-band envelope at a time.

    The ±50% perturbations are deliberately illustrative analyst assumptions;
    they are not BWRX-300 directional capability claims.
    """
    base_up = cfg.BWRX_J_RAMP_BANDS
    base_down = cfg.BWRX_J_RAMP_BANDS

    def scaled(bands, factor):
        return tuple((lo, hi, rate * factor) for lo, hi, rate in bands)

    cases = [
        ("symmetric reference", base_up, base_down),
        ("upward rates ×0.5", scaled(base_up, 0.5), base_down),
        ("downward rates ×0.5", base_up, scaled(base_down, 0.5)),
        ("upward rates ×1.5", scaled(base_up, 1.5), base_down),
        ("downward rates ×1.5", base_up, scaled(base_down, 1.5)),
    ]
    rows = []
    for label, up_bands, down_bands in cases:
        p = load_following_piecewise(target, cfg.BWRX_J_MIN_FRAC * P, P,
                                     up_bands, down_bands, dt=cfg.DT_MIN,
                                     p_rated=P)
        row = metrics(p, target, P, cfg.DT_MIN, cfg.BWRX_J_MIN_FRAC * P)
        row.update(constraint_report_piecewise(
            p, target, cfg.BWRX_J_MIN_FRAC * P, P, cfg.DT_MIN))
        rows.append({"Scenario": label,
                     "Upward_50_90_rate_pct_per_min": up_bands[0][2] * 100,
                     "Upward_90_100_rate_pct_per_min": up_bands[1][2] * 100,
                     "Downward_50_90_rate_pct_per_min": down_bands[0][2] * 100,
                     "Downward_90_100_rate_pct_per_min": down_bands[1][2] * 100,
                     **row})
    df = pd.DataFrame(rows)
    df.to_csv(cfg.CSV_DIR / "directional_ramp_sensitivity.csv", index=False,
              float_format="%.8f")
    return df


def run_efficiency_sensitivity(target, p_dispatch):
    rows = []
    for penalty in (0.0, 0.05, 0.10):
        thermal = part_load_thermal_input(p_dispatch, penalty=penalty)
        rows.append({"Illustrative_penalty_coefficient": penalty,
                     "Assumed_efficiency_at_50pct_%": cfg.ETA0 * (1 - penalty * 0.25) * 100,
                     "Assumed_efficiency_at_75pct_%": cfg.ETA0 * (1 - penalty * 0.0625) * 100,
                     "Assumed_efficiency_at_100pct_%": cfg.ETA0 * 100,
                     "Thermal_energy_MWhth": float(thermal.sum() * cfg.DT_MIN / 60.0),
                     "Electrical_energy_MWhe": float(p_dispatch.sum() * cfg.DT_MIN / 60.0)})
    df = pd.DataFrame(rows)
    df.to_csv(cfg.CSV_DIR / "illustrative_part_load_efficiency.csv", index=False, float_format="%.8f")
    return df


def save(fig, name):
    fig.savefig(cfg.FIG_DIR / name, dpi=220, bbox_inches="tight")
    plt.close(fig)


def fig_profiles(frames):
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    for name, frame in frames.items():
        ax.plot(frame.hour, frame.target_MW, lw=1.8, label=PROFILE_TITLE[name])
    ax.set(xlim=(0, 24), xlabel="Time of day (h)", ylabel="Requested unit output (MWe)",
           title="Synthetic study inputs (not measured grid data)")
    ax.set_xticks(range(0, 25, 3)); ax.legend(frameon=False)
    save(fig, "fig1_synthetic_profiles.png")


def fig_dispatch(target, trajectories):
    fig, (a, b) = plt.subplots(2, 1, figsize=(8.4, 5.7), sharex=True,
                               gridspec_kw={"height_ratios": [3, 1.2], "hspace": 0.08})
    h = np.arange(target.size) / 60.0
    a.plot(h, target, "k--", lw=1.5, label="Requested output")
    for key in ("A", "B", "C", "R"):
        y = trajectories[f"case_{key}_MW"]
        a.plot(h, y, color=COLORS[key], lw=1.2, label=LABEL[key])
        b.plot(h, target - y, color=COLORS[key], lw=1.0, label=key)
    y = trajectories["case_BWRX_J_MW"]
    a.plot(h, y, color=COLORS["BWRX-J"], lw=1.7, label=LABEL["BWRX-J"])
    b.plot(h, target - y, color=COLORS["BWRX-J"], lw=1.4)
    a.set(ylabel="Net electrical output (MWe)", title="P2 dispatch comparison")
    a.set_ylim(60, 320); a.legend(frameon=False, ncol=2, fontsize=7.5)
    b.axhline(0, color="black", lw=0.6)
    b.set(xlabel="Time of day (h)", ylabel="Target - output (MW)")
    b.set_xticks(range(0, 25, 3))
    save(fig, "fig2_dispatch_comparison.png")


def fig_ramp_envelope():
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.plot([50, 90], [0.5, 0.5], lw=3, label="Detailed Rev J Sec. 3.2: 50-90%")
    ax.plot([90, 100], [2.0, 2.0], lw=3, label="Detailed Rev J Sec. 3.2: 90-100%")
    ax.plot([50, 100], [0.5, 0.5], "k--", lw=1.7,
            label="Conservative 0.5%/min interpretation (ARIS / Rev J Sec. 16.1)")
    ax.set(xlim=(48, 102), ylim=(0, 2.3), xlabel="Operating power (% rated)",
           ylabel="Maximum manoeuvring rate (% rated/min)",
           title="Published BWRX-300 power-manoeuvring rate descriptions")
    ax.legend(frameon=False, fontsize=8)
    save(fig, "fig3_bwrx_ramp_envelope.png")


def fig_factorial(df):
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.0, 3.8))
    f = df[df.Experiment == "minimum-output sweep"]
    a.plot(f.P_min_frac * 100, f.RMSE_MW, marker="o", label="RMSE")
    a2 = a.twinx(); a2.plot(f.P_min_frac * 100, f.Target_overproduction_MWh,
                            marker="s", color="#c0392b", label="Overproduction")
    a.set(xlabel="Minimum output (% rated)", ylabel="RMSE (MW)", title="Floor-only effect")
    r = df[df.Experiment == "ramp-rate sweep"]
    b.plot(r.Ramp_frac_per_min * 100, r.RMSE_MW, marker="o", label="RMSE")
    b2 = b.twinx(); b2.plot(r.Ramp_frac_per_min * 100, r.Target_shortfall_MWh,
                            marker="s", color="#c0392b", label="Shortfall")
    b.set(xlabel="Symmetric ramp rate (% rated/min)", ylabel="RMSE (MW)", title="Ramp-only effect")
    # Distinguish the secondary series in compact legends without adding twin-axis
    # labels that collide at the narrow centre gutter between the two panels.
    for axis, twin in ((a, a2), (b, b2)):
        handles = axis.get_lines() + twin.get_lines()
        labels = [line.get_label() for line in handles]
        axis.legend(handles, labels, frameon=False, fontsize=7, loc="best")
    fig.subplots_adjust(wspace=0.38, bottom=0.18)
    save(fig, "fig4_controlled_factorial.png")


def fig_initial_conditions(df):
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.plot(df.Initial_output_frac * 100, df.RMSE_MW, marker="o", label="RMSE")
    ax2 = ax.twinx()
    ax2.plot(df.Initial_output_frac * 100, df.Target_shortfall_MWh, marker="s",
             color="#c0392b", label="Shortfall")
    ax.set(xlabel="Initial output (% rated)", ylabel="RMSE (MW)", title="P2 sensitivity to initial operating condition")
    ax2.set_ylabel("Target shortfall (MWh)")
    save(fig, "fig5_initial_condition.png")


def fig_envelope_sensitivity(df):
    matrix = df.pivot(index="Low_band_ramp_frac_per_min",
                      columns="High_band_ramp_frac_per_min", values="RMSE_MW")
    fig, ax = plt.subplots(figsize=(6.8, 4.0))
    im = ax.imshow(matrix.values, cmap="viridis", aspect="auto")
    fig.colorbar(im, ax=ax, label="RMSE (MW)")
    ax.set_xticks(range(len(matrix.columns)), [f"{x*100:.2f}" for x in matrix.columns])
    ax.set_yticks(range(len(matrix.index)), [f"{x*100:.2f}" for x in matrix.index])
    ax.set(xlabel="90-100% ramp rate (% rated/min)",
           ylabel="50-90% ramp rate (% rated/min)",
           title="P2 sensitivity to the two BWRX-J ramp bands (50% floor fixed)")
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            ax.text(j, i, f"{matrix.values[i, j]:.1f}", ha="center", va="center", color="white")
    save(fig, "fig6_parameter_envelope.png")


def fig_directional_sensitivity(df):
    fig, (a, b) = plt.subplots(1, 2, figsize=(9.2, 4.0))
    x = np.arange(len(df))
    labels = ["Reference", "Up ×0.5", "Down ×0.5", "Up ×1.5", "Down ×1.5"]
    a.bar(x, df.RMSE_MW, label="RMSE (MW)")
    a.set_xticks(x, labels, rotation=25, ha="right")
    a.set_ylabel("RMSE (MW)")
    a.set_title("Tracking error")
    b.bar(x, df.Ramp_up_limited_steps, label="Upward-limited")
    b.bar(x, df.Ramp_down_limited_steps,
          bottom=df.Ramp_up_limited_steps, label="Downward-limited")
    b.set_xticks(x, labels, rotation=25, ha="right")
    b.set_ylabel("Ramp-limited transitions")
    b.set_title("Direction of active constraint")
    b.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    save(fig, "fig7_directional_ramp_sensitivity.png")


def main():
    for folder in (cfg.DATA_DIR, cfg.CSV_DIR, cfg.FIG_DIR):
        folder.mkdir(parents=True, exist_ok=True)
    # Remove stale generated artifacts from prior versions so old and new tables
    # cannot be mistaken for one coherent release.
    for old in cfg.CSV_DIR.iterdir():
        if old.is_file() and old.suffix.lower() in {".csv", ".json"}:
            old.unlink()
    for old in cfg.FIG_DIR.iterdir():
        if old.is_file() and old.suffix.lower() == ".png":
            old.unlink()
    frames, result_table, trajectories = run_profiles()
    p2 = frames["P2_duck_curve"]["target_MW"].to_numpy()
    factorial = run_factorial(p2)
    initial = run_initial_conditions(p2)
    uncertainty, uncertainty_summary = run_parameter_envelope(p2)
    directional = run_directional_sensitivity(p2)
    part_load = run_efficiency_sensitivity(p2, trajectories["P2_duck_curve"]["case_BWRX_J_MW"])
    fig_profiles(frames)
    fig_dispatch(p2, trajectories["P2_duck_curve"])
    fig_ramp_envelope()
    fig_factorial(factorial)
    fig_initial_conditions(initial)
    fig_envelope_sensitivity(uncertainty)
    fig_directional_sensitivity(directional)

    generated_files = sorted(
        list(cfg.DATA_DIR.glob("profile_*.csv")) +
        list(cfg.CSV_DIR.glob("*.csv")) +
        list(cfg.FIG_DIR.glob("*.png"))
    )
    output_sha256 = {}
    for path in generated_files:
        try:
            relpath = str(path.relative_to(cfg.ROOT))
        except ValueError:
            relpath = path.name
        output_sha256[relpath] = sha256(path.read_bytes()).hexdigest()

    meta = {
        "model_version": __version__,
        "run_timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": sys.version.split()[0], "platform": platform.platform(),
        "numpy": np.__version__, "pandas": pd.__version__, "matplotlib": matplotlib.__version__,
        "P_E_RATED_MWe": P, "P_TH_RATED_MWth": cfg.P_TH_RATED,
        "rated_point_efficiency_fraction": cfg.ETA0, "synthetic_dt_minutes": cfg.DT_MIN,
        "synthetic_duration_hours": cfg.HOURS,
        "legacy_cases": cfg.CASES,
        "BWRX_J_minimum_output_fraction": cfg.BWRX_J_MIN_FRAC,
        "BWRX_J_ramp_bands": cfg.BWRX_J_RAMP_BANDS,
        "directional_sensitivity_factors": [0.5, 1.5],
        "data_classification": "synthetic targets; external OPSD workflow is a separate opt-in case",
        "parameter_envelope_is_probabilistic": False,
        "generated_file_sha256": output_sha256,
    }
    (cfg.CSV_DIR / "run_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(result_table[["Profile", "Case", "Energy_MWh", "RMSE_MW", "Target_shortfall_MWh",
                        "Target_overproduction_MWh"]].round(3).to_string(index=False))
    print("\nControlled comparisons:")
    print(factorial[["Experiment", "P_min_frac", "Ramp_frac_per_min", "RMSE_MW"]].round(3).to_string(index=False))
    print("\nP2 asymmetric directional sensitivity:")
    print(directional[["Scenario", "RMSE_MW", "Target_shortfall_MWh",
                       "Target_overproduction_MWh", "Ramp_up_limited_steps",
                       "Ramp_down_limited_steps"]].round(3).to_string(index=False))
    print("\nP2 BWRX-J parameter envelope RMSE (min/median/max):",
          round(uncertainty.RMSE_MW.min(), 3), round(uncertainty.RMSE_MW.median(), 3),
          round(uncertainty.RMSE_MW.max(), 3))
    print("\nPart-load thermal sensitivity:")
    print(part_load.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
