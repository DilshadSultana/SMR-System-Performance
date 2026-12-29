# Verification and validation evidence (version 1.2.0)

## 1. What is verified

The implementation is tested against its own mathematical specification using independent hand calculations and limiting cases. The current 77-test suite includes:

- constant-ramp output bounds and up/down limits;
- exact analytical step-response duration;
- piecewise ramp-band crossing and travel-time benchmarks in both directions, including an independent closed-form cross-band time-budget check;
- floor/ceiling clipping and ramp constraint accounting;
- initial-state and asymmetric-ramp requirements;
- energy, capacity factor, MAE, RMSE, shortfall and overproduction hand calculations;
- preservation (not rescaling) of external MW time series;
- input validation and multi-step/multi-day sequence handling;
- v1.1.0 regression values for the original P1 cases;
- validation that piecewise envelopes cover the model's operating interval;
- separate asymmetric upward/downward piecewise-envelope behaviour;
- end-to-end OPSD extraction and dispatch-analysis smoke tests using a synthetic fixture, including UTC-grid completeness validation and SHA-256 provenance metadata;
- invalid external allocation-fraction rejection;
- full output-pipeline smoke tests.

The BWRX-300 detailed-rate numerical benchmark is independently calculable from the cited maximum ramp rates: 50 to 90% is a 120 MWe change, requiring 80 minutes at 1.5 MWe/min; 90 to 100% is 30 MWe, requiring 5 minutes at 6 MWe/min. The piecewise integrator therefore requires 85 minutes for a 50-to-100% change under the Section 3.2 interpretation mapped onto net electrical output. This is an analytical benchmark of the implemented reduced-order assumption, not validation of whole-plant electrical response. The same result is tested in reverse because this model applies the mapped rate bands symmetrically; that symmetry is an analyst assumption, not a measured plant characteristic.

A separate conservative uniform 0.5%/minute case requires 100 minutes for 50 to 100% (150 MWe / 1.5 MWe/min). Both reference interpretations are retained because the public general description presents different levels of detail in Sections 3.2 and 16.1.

## 2. What is not validated

No BWRX-300 plant has been represented by an accessible operational time series in this study. No vendor controller, proprietary core-management code, plant test, or independently validated plant dynamic simulator is available to compare against. Consequently:

- the project is **verified at the software/equation level**;
- its BWRX-300 ramp-envelope case is **checked for consistency with published design-description values**;
- its actual-plant predictive validity is **not established**.

The OPSD adapter is designed to process observed external electricity-system data for a context case. In this release, the end-to-end adapter is tested against a synthetic fixture, but the full third-party OPSD data file has not been downloaded and no empirical OPSD case is included in the reported results. Even a successful run on actual grid data would not validate reactor dynamics: it would provide an external request signal only.

## 3. Required future validation evidence

A plant-level validation claim would require time-aligned plant measurements or a vendor/utility-approved reference simulation, including at minimum: initial operating power, requested setpoint, measured net electrical output, time resolution, operating mode, constraints/hold periods, and metadata for control-rod manoeuvring versus turbine bypass/steam dumping. Validation should then compare predicted and observed trajectories using pre-defined metrics (bias, MAE/RMSE, maximum deviation, response time and ramp compliance) on records not used to tune the model.

Without that evidence, the manuscript must retain the limitation statement and must not call the model plant-validated.

## 4. Reproduction

Run `python -m pytest -q` and `python run_study.py`. The run writes tables, metadata and figures. The external OPSD profile is optional and described in `data/external/README.md`.
