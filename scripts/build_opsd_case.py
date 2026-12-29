"""Extract one actual German net-load proxy day from OPSD's public 15-min CSV.

Example:
  python scripts/build_opsd_case.py --csv PATH_TO_CSV/time_series_15min_singleindex.csv \
      --date 2020-06-15 --allocation-fraction 0.005

The OPSD 15-min CSV is a large public download (about 107 MB). See
 data/external/README.md for source, fields, licence and interpretation.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import pandas as pd

LOAD = "DE_load_actual_entsoe_transparency"
SOLAR = "DE_solar_generation_actual"
WIND_TOTAL = "DE_wind_generation_actual"
WIND_ON = "DE_wind_onshore_generation_actual"
WIND_OFF = "DE_wind_offshore_generation_actual"
DATASET_DOI = "https://doi.org/10.25832/time_series/2020-10-06"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", required=True, type=Path, help="OPSD time_series_15min_singleindex.csv")
    ap.add_argument("--date", required=True, help="UTC date, YYYY-MM-DD; choose a complete non-DST day")
    ap.add_argument("--allocation-fraction", type=float, default=0.005,
                    help="explicit share of residual load assigned as the 300-MWe unit target (default 0.005)")
    ap.add_argument("--output", type=Path, default=Path("data/external"))
    args = ap.parse_args()

    if not args.csv.exists():
        raise SystemExit(f"CSV not found: {args.csv}")
    if (not math.isfinite(args.allocation_fraction) or
            not 0 < args.allocation_fraction <= 1):
        raise SystemExit("--allocation-fraction must be finite and in (0, 1]")
    date = pd.Timestamp(args.date, tz="UTC")
    end = date + pd.Timedelta(days=1)

    header = pd.read_csv(args.csv, nrows=0).columns.tolist()
    wind_cols = [WIND_TOTAL] if WIND_TOTAL in header else [WIND_ON, WIND_OFF]
    required = ["utc_timestamp", LOAD, SOLAR, *wind_cols]
    missing = [x for x in required if x not in header]
    if missing:
        raise SystemExit("Missing OPSD fields: " + ", ".join(missing))

    data = pd.read_csv(args.csv, usecols=required, low_memory=False)
    data["timestamp_utc"] = pd.to_datetime(data["utc_timestamp"], utc=True, errors="coerce")
    data = data.dropna(subset=["timestamp_utc"])
    data = data[(data.timestamp_utc >= date) & (data.timestamp_utc < end)].copy()
    data = data.sort_values("timestamp_utc").drop_duplicates("timestamp_utc")
    if len(data) != 96:
        raise SystemExit(f"Expected 96 quarter-hour intervals for {args.date} UTC; found {len(data)}. "
                         "Choose a complete day with 96 intervals.")
    expected = pd.date_range(start=date, periods=96, freq="15min")
    actual = pd.DatetimeIndex(data["timestamp_utc"])
    if not actual.equals(expected):
        raise SystemExit("Selected day must contain every UTC quarter-hour timestamp from 00:00 to 23:45 exactly once.")
    numeric_cols = [LOAD, SOLAR, *wind_cols]
    data[numeric_cols] = data[numeric_cols].apply(pd.to_numeric, errors="coerce")
    if data[numeric_cols].isna().any().any():
        raise SystemExit("Selected day contains missing load/wind/solar values; choose another complete day.")

    wind = data[wind_cols].sum(axis=1)
    residual = data[LOAD] - data[SOLAR] - wind
    # Preserve negative residual values as evidence of surplus renewable output;
    # the online-unit model then records the unavoidable floor overproduction.
    data_out = pd.DataFrame({
        "timestamp_utc": data.timestamp_utc.dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "load_MW": data[LOAD].astype(float),
        "solar_generation_MW": data[SOLAR].astype(float),
        "wind_generation_MW": wind.astype(float),
        "residual_load_proxy_MW": residual.astype(float),
        "allocation_fraction": args.allocation_fraction,
        "target_MW": residual.astype(float) * args.allocation_fraction,
    })
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / f"opsd_de_{args.date}_utc.csv"
    data_out.to_csv(path, index=False, float_format="%.8f")
    metadata = {
        "dataset": "Open Power System Data time series, release 2020-10-06",
        "dataset_doi": DATASET_DOI,
        "source_file": str(args.csv.resolve()),
        "source_file_sha256": sha256_file(args.csv),
        "selected_date_utc": args.date,
        "timezone": "UTC",
        "interval_minutes": 15,
        "interval_count": 96,
        "input_fields": ["utc_timestamp", LOAD, SOLAR, *wind_cols],
        "residual_load_proxy_definition": "actual load - actual solar generation - actual wind generation",
        "allocation_fraction": args.allocation_fraction,
        "unit_target_definition": "allocation_fraction * residual_load_proxy_MW",
        "allocation_fraction_is_analyst_assumption": True,
        "rescaling_applied": False,
        "derived_profile_file": path.name,
        "derived_profile_sha256": sha256_file(path),
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "evidence_boundary": "External electricity-system context only; not a nuclear plant setpoint and not reactor-model validation.",
    }
    metadata_path = args.output / f"opsd_de_{args.date}_utc_metadata.json"
    metadata_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path}")
    print(f"Wrote {metadata_path}")
    print(f"Intervals: {len(data_out)} at 15 min; allocation fraction: {args.allocation_fraction:g}")
    print(f"Residual-load proxy range: {residual.min():.1f} to {residual.max():.1f} MW")
    print(f"Unit target range: {data_out.target_MW.min():.1f} to {data_out.target_MW.max():.1f} MWe")


if __name__ == "__main__":
    main()
