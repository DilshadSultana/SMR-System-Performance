"""Deterministic illustrative targets and non-rescaling external time-series helpers."""
import numpy as np
import pandas as pd

from . import config as cfg


def _gauss(t, centre, width):
    return np.exp(-((t - centre) / width) ** 2)


def _logistic(t, centre, width):
    return 1.0 / (1.0 + np.exp(-(t - centre) / width))


def _scale(raw, lo, hi):
    span = raw.max() - raw.min()
    if not np.isfinite(span) or span <= 0:
        raise ValueError("profile shape is constant or not finite")
    return (lo + (hi - lo) * (raw - raw.min()) / span) * cfg.P_E_RATED


def _frame(t, target_mw):
    return pd.DataFrame({"minute": t * 60.0, "hour": t, "target_MW": target_mw})


def evening_peak():
    """P1: synthetic overnight trough, daytime shoulders and evening peak."""
    t = np.arange(cfg.N_STEPS) * cfg.DT_MIN / 60.0
    raw = (0.50 - 0.22 * _gauss(t, 3.5, 3.0) + 0.18 * _gauss(t, 8.5, 1.5)
           + 0.15 * _gauss(t, 13.0, 3.5) + 0.20 * _gauss(t, 19.5, 1.8)
           + 0.35 * _gauss(t, 18.5, 0.38))
    return _frame(t, _scale(raw, *cfg.PROFILE_RANGE["P1_evening_peak"]))


def duck_curve():
    """P2: synthetic net-load-style shape with midday dip and evening climb."""
    t = np.arange(cfg.N_STEPS) * cfg.DT_MIN / 60.0
    raw = (0.62 + 0.10 * _gauss(t, 7.5, 1.4)
           - 0.38 * _gauss(t, 13.0, 2.8)
           + 0.55 * _logistic(t, 17.0, 0.065) * np.exp(-np.clip(t - 20.5, 0, None) / 1.5)
           - 0.10 * _gauss(t, 3.5, 2.5))
    return _frame(t, _scale(raw, *cfg.PROFILE_RANGE["P2_duck_curve"]))


def profile_from_series(hours, values, name="external_series"):
    """Build a profile from an external series without rescaling its MW values.

    `hours` is elapsed time, strictly increasing, and must cover [0, 24). The
    input power/load series is preserved exactly. This function is appropriate
    only when `values` already represent a requested unit-output setpoint in MW;
    system load or net load must first be converted through an explicit allocation
    rule, such as the OPSD adapter in scripts/build_opsd_case.py.
    """
    h = np.asarray(hours, dtype=float)
    y = np.asarray(values, dtype=float)
    if h.ndim != 1 or h.shape != y.shape or h.size < 2:
        raise ValueError("hours and values must be 1-D arrays of equal length (>= 2)")
    if not (np.all(np.isfinite(h)) and np.all(np.isfinite(y))):
        raise ValueError("hours and values must be finite")
    if np.any(np.diff(h) <= 0):
        raise ValueError("hours must be strictly increasing")
    if h[0] < 0 or h[-1] >= 24:
        raise ValueError("hours must lie in [0, 24)")
    if np.any(y < 0):
        raise ValueError("values must be non-negative")
    return pd.DataFrame({"hour": h, "minute": h * 60.0, "target_MW": y,
                         "profile": name})


BUILTIN = {"P1_evening_peak": evening_peak, "P2_duck_curve": duck_curve}
