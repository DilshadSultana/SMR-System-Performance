"""Transparent system-level SMR dispatch model and performance metrics."""
import numpy as np
import pandas as pd
import config as cfg


def _finite_scalar(name, value, *, positive=False, nonnegative=False):
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a finite number.") from None
    if not np.isfinite(x):
        raise ValueError(f"{name} must be finite.")
    if positive and x <= 0:
        raise ValueError(f"{name} must be greater than zero.")
    if nonnegative and x < 0:
        raise ValueError(f"{name} must be non-negative.")
    return x


def gauss(t, centre, width):
    """Dimensionless Gaussian-shaped profile component."""
    width = _finite_scalar("width", width, positive=True)
    return np.exp(-((np.asarray(t, dtype=float) - centre) / width) ** 2)


def make_demand_profile():
    """Return a synthetic 24-h target-output profile (MW) at configured resolution."""
    minutes = np.arange(cfg.N_STEPS, dtype=float) * cfg.DT_MIN
    t = minutes / 60.0
    raw = (0.50
           - 0.22 * gauss(t, 3.5, 3.0)
           + 0.18 * gauss(t, 8.5, 1.5)
           + 0.15 * gauss(t, 13.0, 3.5)
           + 0.20 * gauss(t, 19.5, 1.8)
           + 0.35 * gauss(t, 18.5, 0.38))
    span = raw.max() - raw.min()
    if not np.isfinite(span) or span <= 0:
        raise ValueError("Synthetic profile normalization requires a non-constant finite signal.")
    frac = cfg.DEMAND_TROUGH_FRAC + (cfg.DEMAND_PEAK_FRAC - cfg.DEMAND_TROUGH_FRAC) * ((raw - raw.min()) / span)
    return pd.DataFrame({"minute": minutes, "hour": t, "target_MW": frac * cfg.P_E_RATED})


def thermal_from_electrical(p_e):
    """Convert MWe to MWth using the simplified constant ratio ETA0."""
    p = np.asarray(p_e, dtype=float)
    if p.size == 0 or not np.all(np.isfinite(p)):
        raise ValueError("p_e must contain at least one finite value.")
    if not np.isfinite(cfg.ETA0) or cfg.ETA0 <= 0:
        raise ValueError("ETA0 must be positive and finite.")
    return p / cfg.ETA0


def load_following(target, p_min, p_max, ramp_up, ramp_down, dt=cfg.DT_MIN, p0=None):
    """Calculate feasible output (MW) under bounds and asymmetric ramp limits.

    `p0=None` uses a steady-start convention: the first sample is initialized
    directly at the first bounded target, so no pre-simulation ramp is modeled.
    If `p0` is supplied, it is the output assigned at the first sample (clipped
    to bounds); the ramp constraint applies between subsequent samples.
    Ramp rates are MW/min and dt is minutes. This is not a plant controller.
    """
    target = np.asarray(target, dtype=float)
    if target.ndim != 1 or target.size == 0:
        raise ValueError("target must be a non-empty one-dimensional array.")
    if not np.all(np.isfinite(target)):
        raise ValueError("target must contain only finite values.")
    p_min = _finite_scalar("p_min", p_min)
    p_max = _finite_scalar("p_max", p_max)
    ramp_up = _finite_scalar("ramp_up", ramp_up, nonnegative=True)
    ramp_down = _finite_scalar("ramp_down", ramp_down, nonnegative=True)
    dt = _finite_scalar("dt", dt, positive=True)
    if p_min < 0 or p_max <= 0 or p_min > p_max:
        raise ValueError("Require 0 <= p_min <= p_max and p_max > 0.")
    if p0 is not None:
        p0 = _finite_scalar("p0", p0)

    bounded = np.clip(target, p_min, p_max)
    p = np.empty_like(bounded)
    p[0] = bounded[0] if p0 is None else np.clip(p0, p_min, p_max)
    for i in range(1, len(p)):
        lo = p[i - 1] - ramp_down * dt
        hi = p[i - 1] + ramp_up * dt
        p[i] = np.clip(bounded[i], lo, hi)
        p[i] = np.clip(p[i], p_min, p_max)
    return p


def metrics(p, target, p_rated=cfg.P_E_RATED, dt=cfg.DT_MIN, p_min=None):
    """Calculate energy (MWh), capacity factor and target-tracking indicators.

    Each sample represents one full `dt` interval; therefore 1,440 one-minute
    samples represent 24 hours under this model's sample-duration convention.
    Target shortfall/overproduction are deviations from the requested target,
    not measured grid unmet demand or actual market surplus.
    """
    p = np.asarray(p, dtype=float)
    target = np.asarray(target, dtype=float)
    p_rated = _finite_scalar("p_rated", p_rated, positive=True)
    dt = _finite_scalar("dt", dt, positive=True)
    if p.ndim != 1 or target.ndim != 1 or p.size == 0:
        raise ValueError("p and target must be non-empty one-dimensional arrays.")
    if p.size != target.size:
        raise ValueError("p and target must have equal lengths.")
    if not np.all(np.isfinite(p)) or not np.all(np.isfinite(target)):
        raise ValueError("p and target must contain only finite values.")
    if np.any(p < -1e-10) or np.any(p > p_rated + 1e-8):
        raise ValueError("p must remain within [0, p_rated].")
    if p_min is not None:
        p_min = _finite_scalar("p_min", p_min)
        if p_min < 0 or p_min > p_rated:
            raise ValueError("p_min must be within [0, p_rated].")
    dt_h = dt / 60.0
    duration_h = p.size * dt_h
    err = target - p
    dP = np.diff(p)
    ramp_per_min = dP / dt
    shortfall = float(np.sum(np.clip(err, 0, None)) * dt_h)
    overproduction = float(np.sum(np.clip(-err, 0, None)) * dt_h)
    out = {
        "Energy_MWh": float(np.sum(p) * dt_h),
        "Avg_output_MW": float(np.mean(p)),
        "Capacity_factor_%": float(np.sum(p) * dt_h / (p_rated * duration_h) * 100),
        "Min_output_MW": float(np.min(p)),
        "Max_output_MW": float(np.max(p)),
        "MAE_MW": float(np.mean(np.abs(err))),
        "RMSE_MW": float(np.sqrt(np.mean(err ** 2))),
        "Max_abs_error_MW": float(np.max(np.abs(err))),
        "Target_shortfall_energy_MWh": shortfall,
        "Target_overproduction_energy_MWh": overproduction,
        # Backward-compatible aliases retained for existing result consumers.
        "Unmet_energy_MWh": shortfall,
        "Excess_energy_MWh": overproduction,
        "Max_ramp_up_MW_per_min": float(max(0.0, ramp_per_min.max())) if dP.size else 0.0,
        "Max_ramp_down_MW_per_min": float(min(0.0, ramp_per_min.min())) if dP.size else 0.0,
        "Ramping_steps": int(np.sum(np.abs(dP) > 1e-9)),
        "Total_variation_MW": float(np.sum(np.abs(dP))),
        "Hours_at_max": float(np.sum(p >= p_rated - 1e-9) * dt_h),
        "Hours_at_min": float(np.sum(p <= p_min + 1e-9) * dt_h) if p_min is not None else float("nan"),
    }
    return out
