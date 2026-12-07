# BWRX-300 reference parameters and provenance

**Accessed:** 5 December 2026  
**Purpose:** Traceable reference inputs for a simplified system-level dispatch study.

| Parameter | Model value | Definition / status | Source |
|---|---:|---|---|
| Rated electrical output | 300 MWe | Net electrical output to grid, as stated on GE Vernova's BWRX-300 technology page | [GE Vernova, BWRX-300 SMR Technology](https://www.gevernova.com/nuclear/uk-smr/smr-technology) |
| Reactor thermal output | 870 MWth | Reference thermal output | [GE Vernova, BWRX-300 SMR Technology](https://www.gevernova.com/nuclear/uk-smr/smr-technology); [BWRX-300 General Description, Rev. J](https://www.gevernova.com/content/dam/gevernova-nuclear/global/en_us/documents/carbon-free-power/005N9751-BWRX-300-General-Description.pdf) |
| Nominal ratio | 0.3448276 | Derived as 300/870; a constant-ratio approximation, not a detailed cycle efficiency | Derived by this project from the two values above |
| Load-following reference | 50–100% and 0.5% rated power/min | IAEA ARIS entry describes daily manoeuvring between 100% and 50% at 0.5%/min | [IAEA ARIS BWRX-300 data sheet](https://aris.iaea.org/api/DSR/Download?DSRRequestId=60) |

## Gross/net distinction

This project uses **300 MWe net to grid** because that is the definition stated on GE Vernova's current BWRX-300 technology page. Do not describe this as gross output. Other public documents and revisions may show gross output values (including approximately 300 MWe in older documents or approximately 316 MWe in a later general-description table). Those figures are not interchangeable with net output.

The 870 MWth rating is a reactor thermal reference value. The ratio 300/870 is used only to scale thermal and electrical power in a deliberately simplified, constant-ratio relationship. It does not represent a validated turbine-cycle efficiency or a part-load efficiency curve.

## Operating constraints used in the simulations

Cases A–C in `config.py` are **analyst-selected illustrative sensitivity cases**:

| Case | Minimum output | Ramp-up and ramp-down rate |
|---|---:|---:|
| A | 50% of rated electrical output | 1% of rated output/min |
| B | 40% | 2%/min |
| C | 30% | 5%/min |

They are not represented as BWRX-300 vendor limits. The IAEA ARIS source reports a 50–100% daily manoeuvring range and 0.5%/min. That public reference is documented here for context but is **not silently substituted** for the original A–C sensitivity cases. The sensitivity grid contains the same combination (50% minimum, 0.5%/min), and its result is reported in the README as a separately labelled, source-informed reference point. The precise interpretation and applicability of the ARIS data should still be reviewed before drawing plant-specific conclusions.

## Source hierarchy and limitations

- GE Vernova is the design vendor; its values are vendor-published design information.
- IAEA ARIS is an international reference database; the listed manoeuvring data is not a substitute for an operating licence, plant operating procedure or independent validation dataset.
- No plant operating history, proprietary controller data or validated plant transient dataset is used in this project.
