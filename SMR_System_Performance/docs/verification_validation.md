# Verification and validation statement

## Code verification performed

The model has been checked against automated tests for:

- Constant-output energy and capacity-factor calculations.
- A hand-calculated 70%-rated energy case.
- Output bounds and upward/downward ramp limits.
- Steady-start and supplied-initial-output conventions.
- Zero ramp and non-default time step behaviour.
- Invalid, empty, non-finite and dimensionally inconsistent inputs.
- Target-shortfall and target-overproduction metric calculations.
- Constant-ratio thermal/electrical conversion.
- Trajectory invariants for the configured illustrative cases.

**Latest test result:** 19 tests passed using `python -m pytest -q`.

## Regression comparison

The corrected code was run against the preserved original project. The four original scenario energy values are unchanged to the displayed precision:

| Scenario | Baseline energy (MWh) | Corrected energy (MWh) |
|---|---:|---:|
| Constant baseload | 7,200.000 | 7,200.000 |
| Case A | 4,418.366 | 4,418.366 |
| Case B | 4,273.537 | 4,273.537 |
| Case C | 4,242.111 | 4,242.111 |

The regenerated trajectory CSV contains 1,440 rows, and the sensitivity grid contains 12 combinations, matching the original baseline structure. Metric columns now also include clearer target-deviation names; the older column names are retained as compatibility aliases.

## What this does and does not establish

- **Code verification:** evidence supports that the tested implementation follows the stated simplified equations and constraints for the tested cases.
- **Analytical checks:** selected energy, capacity-factor, conversion and ramp calculations agree with hand-calculated expectations.
- **Regression:** the corrected implementation preserves the original baseline numerical outputs for the four reported strategies.
- **Sensitivity analysis:** results show how the simplified model responds to selected assumed operating constraints.
- **Plant model validation:** not established. No independent BWRX-300 operational dataset, vendor controller model or validated reference simulation has been used.

## Remaining limitations

The model excludes part-load thermal efficiency, start-up and shutdown, outages, availability, fuel-cycle effects, thermal constraints, reserve provision, storage, renewable generation, transmission/network constraints, multi-unit operation, economics and plant-specific control logic. The demand signal is synthetic. Results are therefore limited to the stated profile, model boundary and assumed operating envelope.
