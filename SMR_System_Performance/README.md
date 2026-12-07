# SMR System Performance and Operational Flexibility

**A reproducible, simplified Python model exploring how assumed minimum-output and ramp-rate constraints affect the dispatch of one SMR-referenced generating unit under a synthetic 24-hour target profile.**

Reference technology: GE Vernova Hitachi BWRX-300.

> **Scope:** This is an exploratory system-level dispatch model. It is not a reactor-core, thermal-hydraulics, safety, licensing, grid-adequacy or plant digital-twin model. It has not been validated against actual BWRX-300 operating data. Cases A–C are analyst-selected illustrative constraints, not vendor operating limits.

## Main results

| Strategy | Energy (MWh) | Capacity factor | MAE (MWe) | RMSE (MWe) |
|---|---:|---:|---:|---:|
| Constant full-output baseload | 7,200.000 | 100.00% | 123.3 | 129.4 |
| Case A: 50% minimum, 1%/min ramp | 4,418.366 | 61.37% | 7.5 | 16.1 |
| Case B: 40% minimum, 2%/min ramp | 4,273.537 | 59.35% | 1.3 | 3.9 |
| Case C: 30% minimum, 5%/min ramp | 4,242.111 | 58.92% | 0.0 | 0.0 |

Results apply only to the synthetic target profile and the stated simplified dispatch assumptions. Case C's zero tracking error means that this mathematical dispatch rule followed this particular signal; it does not establish actual plant capability.

## Reference data and assumptions

The model uses 300 MWe net electrical output and 870 MWth thermal output as BWRX-300 reference values. Their ratio (300/870 = 0.3448) is used as a constant-ratio approximation, not as a part-load efficiency curve. Gross and net electrical ratings must not be conflated.

Cases A–C are illustrative. Public IAEA ARIS information separately reports a BWRX-300 load-following range of 50–100% and 0.5%/min; this is documented as context in [`references/plant_parameters.md`](references/plant_parameters.md), not substituted into the original A–C scenarios or treated as independent validation.

## Source-informed reference point

The public IAEA ARIS entry reports a BWRX-300 daily load-following range of 50-100% at 0.5%/min. The sensitivity grid already contains that combination (50% minimum output, 0.5%/min ramp), so it is reported here as a separately labelled reference point and is **not** one of the original Cases A-C:

| Reference point | Energy (MWh) | Capacity factor | MAE (MWe) | RMSE (MWe) |
|---|---:|---:|---:|---:|
| 50% minimum, 0.5%/min ramp (ARIS-informed) | 4,408.399 | 61.23% | 8.6 | 17.1 |

It is slightly less able to follow the sharp evening ramp than Case A (1%/min), as expected from the slower ramp. This remains a result for the synthetic profile only, not plant validation.

## Model and scenarios

- 24-hour synthetic target signal at one-minute resolution (1,440 samples).
- Constant full-output baseload comparison.
- Three illustrative load-following cases with minimum-output and ramp constraints.
- 3 × 4 sensitivity grid for minimum output and ramp rate.
- Energy, capacity factor, MAE, RMSE, target-deviation energy, maximum ramps and time at output bounds.

The sample-duration convention treats each of the 1,440 samples as one minute of represented duration.

## Quick start

Python 3.10 or newer is recommended.

```bash
python -m pip install --user -r requirements.txt
python -m pytest -q        # 19 tests should pass
python run_all.py          # regenerates CSVs, metadata and all 7 figures
```

(If you prefer an isolated environment: `python -m venv .venv`, activate it for your OS, then run the same commands without `--user`.)


`run_all.py` can also be invoked by absolute path from another working directory. It creates output directories automatically and regenerates the profile, CSV files, metadata and all seven figures.

## Repository map

```text
config.py                         Central parameters and cases
smr_model.py                     Profile, dispatch and metrics
run_all.py                       Reproducible pipeline and figures
test_model.py                    Automated verification tests

data/                            Generated synthetic profile and provenance
results/csv/                     Results, trajectories, sensitivity, metadata
results/figures/                 Seven generated figures
references/plant_parameters.md  Sourced ratings and assumption register
docs/model_methodology.md        Equations, dispatch and metric definitions
docs/verification_validation.md Test evidence and validation boundary
reports/technical_report.docx    Technical report
```

## Interpretation

- Case A produces more energy than Cases B and C because its 50% minimum-output constraint prevents the model from reducing output as far during the overnight trough.
- The more restrictive ramp case produces greater tracking error during the sharp evening rise.
- Cases B and C track this synthetic target closely. Their relative performance is specific to the profile shape and the assumed operating limits.
- Capacity factor measures energy production relative to continuous rated output; it is not a flexibility score or a measure of grid value.

## Limitations

No part-load efficiency curve, start-up/shutdown, outage/availability, fuel-cycle or thermal constraints, reserve provision, storage, renewables, network constraints, multi-unit dispatch, economic optimization or plant-specific controller is represented. No independent plant dataset has been used for model validation.

## Documentation

- [Reference parameters and source register](references/plant_parameters.md)
- [Model methodology](docs/model_methodology.md)
- [Verification and validation statement](docs/verification_validation.md)
- [Technical report](reports/technical_report.docx)

## Citation and reuse

Citation metadata is provided in `CITATION.cff`. This project is released under the [MIT License](LICENSE).
