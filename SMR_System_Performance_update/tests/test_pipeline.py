import pandas as pd

import run_study
from smr_dispatch import config as cfg


def test_pipeline_writes_all_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr(cfg, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(cfg, "CSV_DIR", tmp_path / "csv")
    monkeypatch.setattr(cfg, "FIG_DIR", tmp_path / "fig")
    run_study.main()
    assert len(list((tmp_path / "fig").glob("*.png"))) == 7
    table = pd.read_csv(tmp_path / "csv" / "results_table.csv")
    assert set(table["Profile"]) == {"P1_evening_peak", "P2_duck_curve"}
    assert len(pd.read_csv(tmp_path / "csv" / "controlled_factorial_comparisons.csv")) == 4 + 6
    assert len(pd.read_csv(tmp_path / "csv" / "parameter_envelope_sensitivity.csv")) == 9
    assert (tmp_path / "csv" / "initial_condition_sensitivity.csv").exists()
    directional = pd.read_csv(tmp_path / "csv" / "directional_ramp_sensitivity.csv")
    assert len(directional) == 5
    reference = directional.loc[directional.Scenario == "symmetric reference"].iloc[0]
    slow_up = directional.loc[directional.Scenario == "upward rates ×0.5"].iloc[0]
    slow_down = directional.loc[directional.Scenario == "downward rates ×0.5"].iloc[0]
    assert slow_up.Target_shortfall_MWh > reference.Target_shortfall_MWh
    assert slow_down.Target_overproduction_MWh > reference.Target_overproduction_MWh
    assert (tmp_path / "csv" / "run_metadata.json").exists()
