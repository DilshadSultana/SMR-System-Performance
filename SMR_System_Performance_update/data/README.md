# Data

`profile_P1_evening_peak.csv` and `profile_P2_duck_curve.csv` are written by `run_study.py`. Both are synthetic and deterministic: one day, one-minute steps, 1440 rows.

| column | meaning |
|---|---|
| `minute` | minutes since the start of the day |
| `hour` | hours since the start of the day |
| `target_MW` | requested electrical output in MW (MWe at the model boundary) |

They are shapes chosen by me to exercise the constraints. They are not measured demand, a forecast or a grid operator's dispatch. P1 runs between 35 % and 100 % of rated output and P2 between 25 % and 100 %. The formulas are in `smr_dispatch/profiles.py`.

`smr_dispatch.profiles.profile_from_series(hours, values, name="external_series")` is a no-rescaling helper for series that already represent a requested unit-output setpoint in MW. It preserves the supplied timestamps and power values; it does not interpolate or convert system demand. System-level load or net-load data must first be converted to a single-unit target using an explicit, documented allocation rule. The optional OPSD workflow in `scripts/` demonstrates one such rule at native 15-minute resolution. That allocation is an analytical assumption, not a market dispatch instruction.
