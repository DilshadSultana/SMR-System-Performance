# Changelog

## 1.2.0 (2026-12-28)

### Model and engineering depth
- Added a power-dependent piecewise ramp integrator and separate up/down envelope support.
- Added the detailed BWRX-300 General Description Revision J Section 3.2 interpretation: 0.5%/min from 50-90% and 2%/min from 90-100%.
- Retained the uniform 0.5%/min ARIS / Rev J Section 16.1 comparator and documented the two public descriptions rather than collapsing them.
- Added explicit initial-condition analysis, asymmetric required-ramp diagnostics and a directional up/down sensitivity experiment.
- Added an illustrative, analyst-defined part-load efficiency sensitivity without presenting it as BWRX-300 performance data.

### Experimental design and reproducibility
- Added independent floor-only and ramp-only controlled comparisons.
- Added a deterministic two-band ramp-rate envelope with the published 50% minimum held fixed (not a confidence interval).
- Added OPSD 15-minute Germany load/wind/solar extraction and analysis scripts; raw MW values are no longer min/max rescaled by the external-series helper.
- Added external-data adapter tests, analytical piecewise-rate benchmarks and a future plant-validation protocol. The adapter rejects irregular 96-row days and writes source/derived-file SHA-256 provenance records.
- Expanded the automated test suite to 77 tests, including asymmetric-envelope, band-coverage and external adapter end-to-end checks.
- Preserved the complete v1.1.0 archive under `archive/v1.1.0/`.
- Replaced the previous short report with a publication-style technical manuscript and reproducible tables/figures.
- Added SHA-256 checksums for generated profiles, CSV outputs and figures to the run metadata.
- Added a repeatable Markdown-to-DOCX build script and a publication-readiness statement that distinguishes portfolio publication from peer-reviewed empirical claims.
- Added GitHub Actions coverage for Python 3.10–3.13, the automated tests and the deterministic study pipeline.

### Evidence boundary
- This release remains unvalidated against BWRX-300 plant measurements. The report explicitly distinguishes software verification, design-parameter consistency, external grid-data context and plant-level validation.

## 1.1.0 (2026-12-07)
- Original synthetic P1/P2 profiles, fixed symmetric ramp cases, 56 tests and short technical report. Complete snapshot retained in `archive/v1.1.0/`.

## 1.0.1 (2026-12-06)
- Added license, citation file, simplified quick start and ARIS reference point.

## 1.0.0 (2026-12-05)
- Initial tested release.
