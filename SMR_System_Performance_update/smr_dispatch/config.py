"""Transparent study inputs. Sourced design limits and analyst assumptions are separate."""
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CSV_DIR = ROOT / "results" / "csv"
FIG_DIR = ROOT / "results" / "figures"

P_E_RATED = 300.0       # MWe net to grid; source documented in docs/reference_parameters.md
P_TH_RATED = 870.0      # MWth; source documented in docs/reference_parameters.md
ETA0 = P_E_RATED / P_TH_RATED
DT_MIN = 1.0
HOURS = 24.0
N_STEPS = int(round(HOURS * 60.0 / DT_MIN))

# Historical v1.1.0 hypothetical cases retained for reproducibility/comparison.
CASES = {
    "A": {"p_min_frac": 0.50, "ramp_frac": 0.01,  "basis": "analyst assumption"},
    "B": {"p_min_frac": 0.40, "ramp_frac": 0.02,  "basis": "analyst assumption"},
    "C": {"p_min_frac": 0.30, "ramp_frac": 0.05,  "basis": "analyst assumption"},
    "R": {"p_min_frac": 0.50, "ramp_frac": 0.005, "basis": "IAEA ARIS / conservative public reference"},
}

# Detailed normal control-rod drive limits from GEH BWRX-300 General Description Rev J,
# Section 3.2: 0.5% rated power/min in 50-90%; 2%/min in 90-100%.
# These are maximum manoeuvring rates, not an independent validation data set.
BWRX_J_MIN_FRAC = 0.50
BWRX_J_RAMP_BANDS = ((0.50, 0.90, 0.005), (0.90, 1.00, 0.020))
BWRX_J_BASIS = "GEH General Description Rev J, Section 3.2; interpreted as power-band limits"

# ARIS and Rev J Section 16.1 conservative comparator: 0.5%/min over 50-100%.
BWRX_CONSERVATIVE = {"p_min_frac": 0.50, "ramp_frac": 0.005,
                     "basis": "IAEA ARIS / GEH Rev J Section 16.1"}

# Factorial experiments isolate the variables rather than changing both together.
FACTORIAL_MIN_FRACS = [0.30, 0.40, 0.50, 0.60]
FACTORIAL_FIXED_RAMP_FRAC = 0.01
FACTORIAL_RAMP_FRACS = [0.0025, 0.005, 0.01, 0.02, 0.03, 0.05]
FACTORIAL_FIXED_MIN_FRAC = 0.50

# Exploratory deterministic parameter-uncertainty envelope; analyst-selected bounds,
# not vendor uncertainty bounds or probabilistic confidence intervals.
UNCERTAINTY_MIN_FRACS = [0.50]
UNCERTAINTY_LOW_BAND_RATES = [0.0045, 0.0050, 0.0055]
UNCERTAINTY_HIGH_BAND_RATES = [0.0180, 0.0200, 0.0220]

PROFILE_RANGE = {"P1_evening_peak": (0.35, 1.00), "P2_duck_curve": (0.25, 1.00)}


def validate():
    for name, value in (("P_E_RATED", P_E_RATED), ("P_TH_RATED", P_TH_RATED),
                        ("DT_MIN", DT_MIN), ("HOURS", HOURS)):
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be positive and finite")
    if abs(N_STEPS * DT_MIN - HOURS * 60.0) > 1e-9:
        raise ValueError("DT_MIN must divide the simulation length exactly")
    for key, case in CASES.items():
        if not (0 <= case["p_min_frac"] <= 1) or case["ramp_frac"] < 0:
            raise ValueError(f"bad limits in case {key}")
    for key, (lo, hi) in PROFILE_RANGE.items():
        if not (0 <= lo < hi <= 1):
            raise ValueError(f"bad range for {key}")


validate()
