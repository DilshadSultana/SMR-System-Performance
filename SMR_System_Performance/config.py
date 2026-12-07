"""Central configuration for the BWRX-300-referenced dispatch study.

Plant ratings are reference values. Minimum-output and ramp-rate cases A-C are
analyst-selected sensitivity assumptions, not BWRX-300 operating limits.
"""
from pathlib import Path
import math

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
CSV_DIR = ROOT / "results" / "csv"
FIG_DIR = ROOT / "results" / "figures"

# Reference ratings (net electrical output and reactor thermal output).
P_E_RATED = 300.0       # MWe net to grid, reference value
P_TH_RATED = 870.0      # MWth, reference value
ETA0 = P_E_RATED / P_TH_RATED  # derived constant-ratio approximation

# Simulation time grid.
DT_MIN = 1.0
HOURS = 24.0
if DT_MIN <= 0 or HOURS <= 0:
    raise ValueError("DT_MIN and HOURS must be positive.")
N_STEPS = int(round(HOURS * 60.0 / DT_MIN))
if N_STEPS <= 0 or not abs(N_STEPS * DT_MIN - HOURS * 60.0) < 1e-9:
    raise ValueError("The selected time step must divide the simulation duration exactly.")

# Analyst-selected illustrative operating envelopes.
CASES = {
    "A": {"p_min_frac": 0.50, "ramp_frac": 0.01},
    "B": {"p_min_frac": 0.40, "ramp_frac": 0.02},
    "C": {"p_min_frac": 0.30, "ramp_frac": 0.05},
}
BASELINE_CASE = "B"

# Synthetic target profile settings.
DEMAND_TROUGH_FRAC = 0.35
DEMAND_PEAK_FRAC = 1.00


def validate_config():
    """Fail early when global model configuration is physically invalid."""
    for name, value in (("P_E_RATED", P_E_RATED), ("P_TH_RATED", P_TH_RATED),
                        ("DT_MIN", DT_MIN), ("HOURS", HOURS)):
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not (value > 0):
            raise ValueError(f"{name} must be a positive finite number.")
    if not (math.isfinite(DEMAND_TROUGH_FRAC) and math.isfinite(DEMAND_PEAK_FRAC) and 0 <= DEMAND_TROUGH_FRAC <= DEMAND_PEAK_FRAC <= 1):
        raise ValueError("Demand fractions must satisfy 0 <= trough <= peak <= 1.")
    if BASELINE_CASE not in CASES:
        raise ValueError("BASELINE_CASE must identify a configured case.")
    for name, case in CASES.items():
        pmin, ramp = case["p_min_frac"], case["ramp_frac"]
        if not (0 <= pmin <= 1) or not (ramp >= 0):
            raise ValueError(f"Invalid minimum-output or ramp fraction in case {name}.")


validate_config()
