# External electricity-system data case (optional)

The repository includes a reproducible adapter for the Open Power System Data (OPSD) 15-minute time-series package. It is intentionally separate from the synthetic baseline so that a user can reproduce the core model without downloading a large third-party file.

## Dataset

- Publisher: Open Power System Data.
- Package: `time_series_15min_singleindex.csv`, release `2020-10-06`.
- Coverage: 32 European countries; data from 2015 to mid-2020 in this package version.
- Format / size: CSV, approximately 107 MB.
- Source URL: https://data.open-power-system-data.org/time_series/2020-10-06/time_series_15min_singleindex.csv
- Dataset landing page and field documentation: https://data.open-power-system-data.org/time_series/2020-10-06/
- DOI: https://doi.org/10.25832/time_series/2020-10-06
- Licence: the package documents CC BY 4.0 where possible; observe any source-specific restrictions and provide attribution. Read the dataset documentation before redistribution.

## Required OPSD fields

The adapter reads UTC timestamps and German system data:

- `utc_timestamp`
- `DE_load_actual_entsoe_transparency`
- `DE_solar_generation_actual`
- `DE_wind_generation_actual` (preferred); if unavailable, it uses the sum of `DE_wind_onshore_generation_actual` and `DE_wind_offshore_generation_actual`.

The OPSD field guide describes load as total German load in MW, and solar/wind columns as actual generation in MW, with the source fields attributed to ENTSO-E Transparency.

## Reproduction

1. Download `time_series_15min_singleindex.csv` from the OPSD landing page.
2. Choose a complete UTC day that has exactly 96 quarter-hour records (avoid daylight-saving transition days).
3. Extract the day and form a gross residual-load proxy:

   `residual_load_proxy = actual_load - actual_solar_generation - actual_wind_generation`

4. Convert this system-level series to a single-unit allocation target using the explicit, user-selected fraction:

   `unit_target_MWe = allocation_fraction * residual_load_proxy_MW`

   The default is 0.005 (0.5% of residual load), which is an allocation assumption, not a market dispatch instruction or an inferred BWRX-300 setpoint. Choose and report it explicitly.

5. Run:

   ```bash
   python scripts/build_opsd_case.py --csv PATH_TO_CSV --date YYYY-MM-DD --allocation-fraction 0.005
   python scripts/analyze_opsd_case.py --input data/external/opsd_de_YYYY-MM-DD_utc.csv
   ```

The extractor checks that the selected day contains every UTC quarter-hour timestamp from 00:00 through 23:45 exactly once; 96 rows alone are not accepted as proof of a complete day. It writes a companion `opsd_de_YYYY-MM-DD_utc_metadata.json` file with the source CSV SHA-256, selected date, fields, allocation fraction, transformation definition and derived-profile SHA-256. The analysis script writes a further run-metadata JSON with the input profile hash, model assumptions, metrics and output hashes. The profile remains at native 15-minute resolution. No one-minute interpolation or min/max rescaling is applied. The residual-load proxy omits imports/exports, storage, curtailment, other generation constraints, reserve requirements and network constraints. It is therefore a system-context case study, not a market-clearing dispatch simulation and not validation of a nuclear plant.

## Attribution

Cite Open Power System Data and its dataset DOI, and identify the underlying ENTSO-E Transparency data fields. The adapter is original project code; the data belong to their respective publishers and source terms.
