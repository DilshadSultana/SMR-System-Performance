"""Rate-constrained electrical dispatch models and diagnostics.

All power values are MW (electrical unless labelled otherwise), ramp rates are
MW/min, and dt is minutes. These are transparent system-level tracking models,
not reactor-kinetics models, plant controllers, or safety-analysis tools.
"""
from __future__ import annotations

import numpy as np

from . import config as cfg

TOL = 1e-9


def _number(name, value, positive=False, nonnegative=False):
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number") from None
    if not np.isfinite(x):
        raise ValueError(f"{name} must be finite")
    if positive and x <= 0:
        raise ValueError(f"{name} must be > 0")
    if nonnegative and x < 0:
        raise ValueError(f"{name} must be >= 0")
    return x


def _series(name, values):
    a = np.asarray(values, dtype=float)
    if a.ndim != 1 or a.size == 0:
        raise ValueError(f"{name} must be a non-empty 1-D array")
    if not np.all(np.isfinite(a)):
        raise ValueError(f"{name} must be finite")
    return a


def thermal_from_electrical(p_e):
    """Convert MWe to MWth at rated-point constant efficiency only."""
    p = _series("p_e", p_e)
    if np.any(p < 0):
        raise ValueError("p_e must be non-negative")
    return p / cfg.ETA0


def part_load_thermal_input(p_e, penalty=0.0, p_rated=cfg.P_E_RATED,
                            eta_rated=cfg.ETA0):
    """Illustrative part-load thermal input from an assumed efficiency curve.

    eta(x) = eta_rated * [1 - penalty * (1-x)^2], x = P_e/P_rated.
    `penalty` is an analyst-selected sensitivity coefficient, not a BWRX-300
    performance parameter. penalty=0 reproduces constant rated efficiency.
    """
    p = _series("p_e", p_e)
    p_rated = _number("p_rated", p_rated, positive=True)
    eta_rated = _number("eta_rated", eta_rated, positive=True)
    penalty = _number("penalty", penalty, nonnegative=True)
    if penalty >= 1:
        raise ValueError("penalty must be < 1")
    if np.any(p < 0) or np.any(p > p_rated + TOL):
        raise ValueError("p_e must be inside [0, p_rated]")
    load_fraction = p / p_rated
    eta_rel = 1.0 - penalty * (1.0 - load_fraction) ** 2
    eta = eta_rated * eta_rel
    out = np.zeros_like(p)
    mask = p > 0
    out[mask] = p[mask] / eta[mask]
    return out


def load_following(target, p_min, p_max, ramp_up, ramp_down, dt=cfg.DT_MIN, p0=None):
    """Causal rate-limited tracker with fixed symmetric/asymmetric ramp limits.

    The initial sample equals the bounded target when p0 is None (steady-state
    initialisation). With p0 specified, that initial output is clipped to the
    operating bounds and the first requested transition occurs after one dt.
    """
    target = _series("target", target)
    p_min = _number("p_min", p_min, nonnegative=True)
    p_max = _number("p_max", p_max, positive=True)
    ramp_up = _number("ramp_up", ramp_up, nonnegative=True)
    ramp_down = _number("ramp_down", ramp_down, nonnegative=True)
    dt = _number("dt", dt, positive=True)
    if p_min > p_max:
        raise ValueError("need 0 <= p_min <= p_max")
    if p0 is not None:
        p0 = _number("p0", p0)

    wanted = np.clip(target, p_min, p_max)
    out = np.empty_like(wanted)
    out[0] = wanted[0] if p0 is None else np.clip(p0, p_min, p_max)
    for i in range(1, out.size):
        out[i] = np.clip(wanted[i], out[i - 1] - ramp_down * dt,
                         out[i - 1] + ramp_up * dt)
        out[i] = np.clip(out[i], p_min, p_max)
    return out


def _validate_bands(bands, p_rated):
    """Validate ordered (lower_frac, upper_frac, ramp_frac_per_min) bands."""
    if not bands:
        raise ValueError("at least one ramp band is required")
    clean = []
    for i, band in enumerate(bands):
        if len(band) != 3:
            raise ValueError("each ramp band must have lower, upper and rate")
        lo = _number(f"bands[{i}].lower", band[0], nonnegative=True)
        hi = _number(f"bands[{i}].upper", band[1], positive=True)
        rate = _number(f"bands[{i}].rate", band[2], positive=True)
        if lo >= hi or hi > 1.0 + TOL:
            raise ValueError("ramp bands must satisfy 0 <= lower < upper <= 1")
        clean.append((lo, hi, rate * p_rated))
    clean.sort(key=lambda x: x[0])
    for i in range(1, len(clean)):
        if abs(clean[i - 1][1] - clean[i][0]) > TOL:
            raise ValueError("ramp bands must be contiguous and non-overlapping")
    return clean


def _validate_band_coverage(clean_bands, p_min, p_max, p_rated, name):
    """Require a piecewise envelope to cover the entire operating interval."""
    lower = clean_bands[0][0] * p_rated
    upper = clean_bands[-1][1] * p_rated
    if p_min < lower - TOL or p_max > upper + TOL:
        raise ValueError(
            f"{name} must cover operating bounds [{p_min:g}, {p_max:g}] MW; "
            f"available envelope is [{lower:g}, {upper:g}] MW"
        )


def piecewise_step(current, desired, dt, bands, p_rated=cfg.P_E_RATED,
                   direction="both"):
    """Advance toward `desired` using power-dependent ramp bands within one dt.

    Band rates are fractions of rated power per minute. A time step may cross a
    band boundary; the function allocates the remaining time to the next band.
    `direction` can be 'up', 'down', or 'both'.
    """
    current = _number("current", current)
    desired = _number("desired", desired)
    dt = _number("dt", dt, positive=True)
    p_rated = _number("p_rated", p_rated, positive=True)
    if direction not in {"up", "down", "both"}:
        raise ValueError("direction must be 'up', 'down', or 'both'")
    clean = _validate_bands(bands, p_rated)
    band_min = clean[0][0] * p_rated
    band_max = clean[-1][1] * p_rated
    if (current < band_min - TOL or current > band_max + TOL or
            desired < band_min - TOL or desired > band_max + TOL):
        raise ValueError(
            f"current and desired must lie inside ramp envelope [{band_min:g}, {band_max:g}] MW"
        )
    if direction == "up" and desired < current - TOL:
        raise ValueError("desired is below current for an upward step")
    if direction == "down" and desired > current + TOL:
        raise ValueError("desired is above current for a downward step")
    if abs(desired - current) <= TOL:
        return current

    sign = 1.0 if desired > current else -1.0
    remaining = dt
    state = current
    # More iterations than bands should never be needed; the guard catches a
    # malformed boundary condition instead of allowing an infinite loop.
    for _ in range(len(clean) + 2):
        if sign > 0:
            idx = next((j for j, (lo, hi, _) in enumerate(clean)
                        if lo * p_rated - 1e-7 <= state < hi * p_rated - 1e-7), None)
            if idx is None and state >= clean[-1][1] * p_rated - TOL:
                return min(state, desired)
            if idx is None:
                raise ValueError("current power lies outside the supplied ramp bands")
            lo, hi, rate = clean[idx]
            boundary = hi * p_rated
            distance = min(desired, boundary) - state
        else:
            idx = next((j for j in range(len(clean) - 1, -1, -1)
                        if clean[j][0] * p_rated + TOL < state <= clean[j][1] * p_rated + TOL), None)
            if idx is None and state <= clean[0][0] * p_rated + TOL:
                return max(state, desired)
            if idx is None:
                raise ValueError("current power lies outside the supplied ramp bands")
            lo, hi, rate = clean[idx]
            boundary = lo * p_rated
            distance = state - max(desired, boundary)
        possible = rate * remaining
        if possible + TOL >= distance:
            state += sign * distance
            remaining -= distance / rate
            if abs(state - desired) <= TOL:
                return desired
            # We reached a band boundary and continue with any remaining time.
            if remaining <= TOL:
                return state
        else:
            state += sign * possible
            return state
    raise RuntimeError("piecewise ramp integration did not converge")


def load_following_piecewise(target, p_min, p_max, up_bands, down_bands=None,
                             dt=cfg.DT_MIN, p0=None, p_rated=cfg.P_E_RATED):
    """Causal tracker with separate, power-dependent up/down ramp envelopes."""
    target = _series("target", target)
    p_min = _number("p_min", p_min, nonnegative=True)
    p_max = _number("p_max", p_max, positive=True)
    dt = _number("dt", dt, positive=True)
    p_rated = _number("p_rated", p_rated, positive=True)
    if p_min > p_max:
        raise ValueError("need 0 <= p_min <= p_max")
    if p_min < 0 or p_max > p_rated + TOL:
        raise ValueError("operating bounds must lie inside [0, p_rated]")
    down_bands = up_bands if down_bands is None else down_bands
    up_clean = _validate_bands(up_bands, p_rated)
    down_clean = _validate_bands(down_bands, p_rated)
    _validate_band_coverage(up_clean, p_min, p_max, p_rated, "up_bands")
    _validate_band_coverage(down_clean, p_min, p_max, p_rated, "down_bands")
    if p0 is not None:
        p0 = _number("p0", p0)

    wanted = np.clip(target, p_min, p_max)
    out = np.empty_like(wanted)
    out[0] = wanted[0] if p0 is None else np.clip(p0, p_min, p_max)
    for i in range(1, out.size):
        if wanted[i] >= out[i - 1]:
            candidate = piecewise_step(out[i - 1], wanted[i], dt, up_bands,
                                       p_rated, direction="up")
        else:
            candidate = piecewise_step(out[i - 1], wanted[i], dt, down_bands,
                                       p_rated, direction="down")
        out[i] = np.clip(candidate, p_min, p_max)
    return out


def _bounded_target(target, p_min, p_max):
    p_min = _number("p_min", p_min, nonnegative=True)
    p_max = _number("p_max", p_max, positive=True)
    if p_min > p_max:
        raise ValueError("need 0 <= p_min <= p_max")
    return np.clip(_series("target", target), p_min, p_max), p_min, p_max


def required_ramp(target, p_min, p_max, dt=cfg.DT_MIN, p0=None):
    """Minimum symmetric constant ramp for exact tracking, including optional p0."""
    wanted, p_min, p_max = _bounded_target(target, p_min, p_max)
    dt = _number("dt", dt, positive=True)
    changes = np.diff(wanted)
    if p0 is not None:
        initial = np.clip(_number("p0", p0), p_min, p_max)
        changes = np.r_[wanted[0] - initial, changes]
    return float(np.max(np.abs(changes)) / dt) if changes.size else 0.0


def required_ramp_asymmetric(target, p_min, p_max, dt=cfg.DT_MIN, p0=None):
    """Return exact-tracking constant upward and downward ramp requirements."""
    wanted, p_min, p_max = _bounded_target(target, p_min, p_max)
    dt = _number("dt", dt, positive=True)
    changes = np.diff(wanted)
    if p0 is not None:
        initial = np.clip(_number("p0", p0), p_min, p_max)
        changes = np.r_[wanted[0] - initial, changes]
    up = max(0.0, float(np.max(changes))) / dt if changes.size else 0.0
    down = max(0.0, float(-np.min(changes))) / dt if changes.size else 0.0
    return {"Required_ramp_up_MW_per_min": up,
            "Required_ramp_down_MW_per_min": down}


def constraint_report(p, target, p_min, p_max, ramp_up, ramp_down, dt=cfg.DT_MIN):
    """Count floor/ceiling clipping and ramp-limited requested transitions.

    The ramp-limited percentage is measured over the N-1 transitions, not N
    samples. For a one-sample series it is zero.
    """
    p, target = _series("p", p), _series("target", target)
    if p.size != target.size:
        raise ValueError("p and target must have equal lengths")
    p_min = _number("p_min", p_min, nonnegative=True)
    p_max = _number("p_max", p_max, positive=True)
    ramp_up = _number("ramp_up", ramp_up, nonnegative=True)
    ramp_down = _number("ramp_down", ramp_down, nonnegative=True)
    dt = _number("dt", dt, positive=True)
    if p_min > p_max:
        raise ValueError("p_min must not exceed p_max")
    wanted = np.clip(target, p_min, p_max)
    prev = p[:-1]
    up = int(np.sum(wanted[1:] > prev + ramp_up * dt + TOL))
    down = int(np.sum(wanted[1:] < prev - ramp_down * dt - TOL))
    n_intervals = max(0, p.size - 1)
    return {
        "Ramp_up_limited_steps": up,
        "Ramp_down_limited_steps": down,
        "Ramp_limited_steps": up + down,
        "Ramp_limited_%_of_intervals": float((up + down) / n_intervals * 100) if n_intervals else 0.0,
        # Backward-compatible field retained for older scripts; use the interval
        # denominator above for new analysis and reporting.
        "Ramp_limited_%_of_time": float((up + down) / p.size * 100),
        "Floor_clipped_steps": int(np.sum(target < p_min - TOL)),
        "Ceiling_clipped_steps": int(np.sum(target > p_max + TOL)),
    }


def constraint_report_piecewise(p, target, p_min, p_max, dt=cfg.DT_MIN):
    """Count ramp-limited transitions from a piecewise-tracker output series.

    Unlike a constant-rate report, the active ramp allowance changes with power.
    The solver output is compared with the bounded request at each transition;
    any remaining mismatch is attributed to the ramp envelope because output
    clipping has already been applied to the bounded request.
    """
    p, target = _series("p", p), _series("target", target)
    if p.size != target.size:
        raise ValueError("p and target must have equal lengths")
    p_min = _number("p_min", p_min, nonnegative=True)
    p_max = _number("p_max", p_max, positive=True)
    dt = _number("dt", dt, positive=True)
    if p_min > p_max:
        raise ValueError("p_min must not exceed p_max")
    wanted = np.clip(target, p_min, p_max)
    up = int(np.sum(wanted[1:] > p[1:] + TOL))
    down = int(np.sum(wanted[1:] < p[1:] - TOL))
    n_intervals = max(0, p.size - 1)
    return {
        "Ramp_up_limited_steps": up,
        "Ramp_down_limited_steps": down,
        "Ramp_limited_steps": up + down,
        "Ramp_limited_%_of_intervals": float((up + down) / n_intervals * 100) if n_intervals else 0.0,
        "Ramp_limited_%_of_time": float((up + down) / p.size * 100),
        "Floor_clipped_steps": int(np.sum(target < p_min - TOL)),
        "Ceiling_clipped_steps": int(np.sum(target > p_max + TOL)),
    }


def metrics(p, target, p_rated=cfg.P_E_RATED, dt=cfg.DT_MIN, p_min=None):
    """Energy and tracking metrics; each sample represents one complete interval."""
    p, target = _series("p", p), _series("target", target)
    p_rated = _number("p_rated", p_rated, positive=True)
    dt = _number("dt", dt, positive=True)
    if p.size != target.size:
        raise ValueError("p and target must have equal lengths")
    if np.any(p < -1e-10) or np.any(p > p_rated + 1e-8):
        raise ValueError("p must stay inside [0, p_rated]")
    if p_min is not None:
        p_min = _number("p_min", p_min)
        if not 0 <= p_min <= p_rated:
            raise ValueError("p_min must be inside [0, p_rated]")
    h = dt / 60.0
    err = target - p
    dp = np.diff(p) / dt
    energy = float(np.sum(p) * h)
    return {
        "Energy_MWh": energy,
        "Capacity_factor_%": energy / (p_rated * p.size * h) * 100,
        "Min_output_MW": float(p.min()),
        "Max_output_MW": float(p.max()),
        "MAE_MW": float(np.mean(np.abs(err))),
        "RMSE_MW": float(np.sqrt(np.mean(err ** 2))),
        "Max_abs_error_MW": float(np.max(np.abs(err))),
        "Target_shortfall_MWh": float(np.sum(np.clip(err, 0, None)) * h),
        "Target_overproduction_MWh": float(np.sum(np.clip(-err, 0, None)) * h),
        "Max_ramp_up_MW_per_min": float(max(0.0, dp.max())) if dp.size else 0.0,
        "Max_ramp_down_MW_per_min": float(min(0.0, dp.min())) if dp.size else 0.0,
        "Hours_at_max": float(np.sum(p >= p_rated - TOL) * h),
        "Hours_at_min": float(np.sum(p <= p_min + TOL) * h) if p_min is not None else float("nan"),
    }
