# Future plant-validation protocol

The current v1.2.0 model is not validated against an operating BWRX-300 plant. The following protocol defines the evidence needed before making such a claim.

## Minimum data package

A plant owner, vendor or approved simulator would need to provide time-synchronised records containing:

- requested net electrical output / dispatch setpoint;
- measured net electrical output and, where available, gross output;
- reactor thermal power or a suitable core-power proxy;
- control-rod manoeuvring state / mode;
- steam-bypass or condenser-dump state and relevant condenser configuration;
- initial power, operating mode, hold periods and any output-limit activation;
- time stamps, units, sampling frequency, missing-data flags and uncertainty metadata.

## Protocol

1. Separate normal control-rod manoeuvring intervals from turbine bypass/steam-dump intervals; do not fit one ramp envelope to both mechanisms.
2. Use part of the data to identify the applicable envelope and retain a separate, untouched validation set.
3. Compare modelled and measured net electrical trajectories without post-hoc target rescaling.
4. Report bias, MAE, RMSE, maximum absolute deviation, response delay, measured ramp distributions, constraint-hit classification and interval coverage.
5. Evaluate upward and downward manoeuvres and power-band transitions separately.
6. Document exclusions, operating mode, core/cycle context, fuel-management constraints, and any unmodelled hold periods.
7. Preserve the original source file and record its SHA-256 checksum, selected day, timestamp grid, field names, allocation rule, software version and hashes of every derived output.
8. Publish scripts, processed data where permitted, parameter provenance and uncertainty bounds.

## Acceptance criteria to pre-register

Acceptance thresholds should be agreed with the data owner / technical reviewer before model calibration. They must reflect measurement accuracy, control-system sampling, and the intended application. Do not invent a numerical tolerance and retrospectively call it acceptable.

## What cannot substitute for plant validation

- Passing unit tests;
- reproducing an analytical step response;
- matching a datasheet ramp-rate limit;
- processing real grid-demand or renewable-generation data;
- fitting the model to synthetic targets;
- comparing only daily energy or capacity factor.

Those activities respectively demonstrate code correctness, mathematical benchmark consistency, parameter transcription, data handling or behaviour under assumptions. None demonstrates predictive accuracy for a real BWRX-300 unit.
