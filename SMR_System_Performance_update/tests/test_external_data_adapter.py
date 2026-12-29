from pathlib import Path
import subprocess
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def test_opsd_adapter_preserves_native_15min_and_calculates_target(tmp_path):
    stamps = pd.date_range("2020-06-15T00:00:00Z", periods=96, freq="15min")
    frame = pd.DataFrame({
        "utc_timestamp": stamps.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "DE_load_actual_entsoe_transparency": 50000.0,
        "DE_solar_generation_actual": 5000.0,
        "DE_wind_generation_actual": 10000.0,
    })
    source = tmp_path / "opsd.csv"
    frame.to_csv(source, index=False)
    out_dir = tmp_path / "out"
    result = subprocess.run([
        sys.executable, str(ROOT / "scripts" / "build_opsd_case.py"),
        "--csv", str(source), "--date", "2020-06-15",
        "--allocation-fraction", "0.005", "--output", str(out_dir),
    ], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    out = pd.read_csv(out_dir / "opsd_de_2020-06-15_utc.csv")
    assert len(out) == 96
    assert out.target_MW.iloc[0] == 175.0
    assert out.residual_load_proxy_MW.iloc[0] == 35000.0
    assert out.timestamp_utc.iloc[1] == "2020-06-15T00:15:00Z"
    import json
    metadata = json.loads((out_dir / "opsd_de_2020-06-15_utc_metadata.json").read_text())
    assert metadata["allocation_fraction"] == 0.005
    assert metadata["rescaling_applied"] is False
    assert len(metadata["source_file_sha256"]) == 64
    assert metadata["derived_profile_sha256"]


def test_opsd_adapter_rejects_incomplete_day(tmp_path):
    stamps = pd.date_range("2020-06-15T00:00:00Z", periods=95, freq="15min")
    frame = pd.DataFrame({
        "utc_timestamp": stamps.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "DE_load_actual_entsoe_transparency": 50000.0,
        "DE_solar_generation_actual": 5000.0,
        "DE_wind_generation_actual": 10000.0,
    })
    source = tmp_path / "opsd.csv"
    frame.to_csv(source, index=False)
    result = subprocess.run([
        sys.executable, str(ROOT / "scripts" / "build_opsd_case.py"),
        "--csv", str(source), "--date", "2020-06-15", "--output", str(tmp_path / "out"),
    ], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode != 0
    assert "Expected 96" in result.stderr



def test_opsd_adapter_rejects_irregular_96_sample_day(tmp_path):
    stamps = pd.date_range("2020-06-15T00:00:00Z", periods=96, freq="15min").astype(str).tolist()
    stamps[40] = "2020-06-15 10:01:00+00:00"  # still 96 rows, but not a complete quarter-hour grid
    frame = pd.DataFrame({
        "utc_timestamp": stamps,
        "DE_load_actual_entsoe_transparency": 50000.0,
        "DE_solar_generation_actual": 5000.0,
        "DE_wind_generation_actual": 10000.0,
    })
    source = tmp_path / "opsd.csv"
    frame.to_csv(source, index=False)
    result = subprocess.run([
        sys.executable, str(ROOT / "scripts" / "build_opsd_case.py"),
        "--csv", str(source), "--date", "2020-06-15", "--output", str(tmp_path / "out"),
    ], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode != 0
    assert "every UTC quarter-hour timestamp" in result.stderr

def test_opsd_adapter_rejects_invalid_allocation_fraction(tmp_path):
    stamps = pd.date_range("2020-06-15T00:00:00Z", periods=96, freq="15min")
    frame = pd.DataFrame({
        "utc_timestamp": stamps.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "DE_load_actual_entsoe_transparency": 50000.0,
        "DE_solar_generation_actual": 5000.0,
        "DE_wind_generation_actual": 10000.0,
    })
    source = tmp_path / "opsd.csv"
    frame.to_csv(source, index=False)
    result = subprocess.run([
        sys.executable, str(ROOT / "scripts" / "build_opsd_case.py"),
        "--csv", str(source), "--date", "2020-06-15",
        "--allocation-fraction", "1.2", "--output", str(tmp_path / "out"),
    ], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode != 0
    assert "in (0, 1]" in result.stderr


def test_opsd_analysis_runs_on_adapter_fixture(tmp_path):
    stamps = pd.date_range("2020-06-15T00:00:00Z", periods=96, freq="15min")
    frame = pd.DataFrame({
        "utc_timestamp": stamps.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "DE_load_actual_entsoe_transparency": 50000.0 + 1500.0 *
            (1.0 + __import__("numpy").sin(__import__("numpy").linspace(0, 2 * __import__("numpy").pi, 96))),
        "DE_solar_generation_actual": 5000.0,
        "DE_wind_generation_actual": 10000.0,
    })
    source = tmp_path / "opsd.csv"
    frame.to_csv(source, index=False)
    extracted = tmp_path / "extracted"
    built = subprocess.run([
        sys.executable, str(ROOT / "scripts" / "build_opsd_case.py"),
        "--csv", str(source), "--date", "2020-06-15",
        "--allocation-fraction", "0.005", "--output", str(extracted),
    ], cwd=ROOT, capture_output=True, text=True)
    assert built.returncode == 0, built.stderr
    input_file = extracted / "opsd_de_2020-06-15_utc.csv"
    output = tmp_path / "analysis"
    analyzed = subprocess.run([
        sys.executable, str(ROOT / "scripts" / "analyze_opsd_case.py"),
        "--input", str(input_file), "--output", str(output),
    ], cwd=ROOT, capture_output=True, text=True)
    assert analyzed.returncode == 0, analyzed.stderr
    dispatch = pd.read_csv(output / "opsd_de_2020-06-15_utc_dispatch.csv")
    assert len(dispatch) == 96
    assert set(dispatch["initialization"]) == {"steady-state at first bounded target"}
    summary = pd.read_csv(output / "opsd_de_2020-06-15_utc_metrics.csv")
    assert len(summary) == 1 and summary.RMSE_MW.notna().all()
    import json
    metadata = json.loads((output / "opsd_de_2020-06-15_utc_run_metadata.json").read_text())
    assert metadata["validation_statement"].startswith("This analysis is an external grid-context")
    assert len(metadata["dispatch_csv_sha256"]) == 64
