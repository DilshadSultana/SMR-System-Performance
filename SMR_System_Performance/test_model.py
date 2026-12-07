"""Automated model verification tests. Run: pytest -q"""
import numpy as np
import pytest

import config as cfg
from smr_model import load_following, metrics, thermal_from_electrical


def test_constant_full_power_energy_and_capacity_factor():
    p = np.full(cfg.N_STEPS, cfg.P_E_RATED)
    result = metrics(p, p)
    assert result["Energy_MWh"] == pytest.approx(7200.0)
    assert result["Capacity_factor_%"] == pytest.approx(100.0)


def test_constant_70_percent_energy():
    p = np.full(cfg.N_STEPS, 0.7 * cfg.P_E_RATED)
    assert metrics(p, p)["Energy_MWh"] == pytest.approx(5040.0)


def test_steady_start_and_output_bounds():
    target = np.array([50.0, 300.0, 300.0])
    output = load_following(target, 120, 300, 6, 6)
    assert output[0] == pytest.approx(120.0)
    assert output.min() >= 120
    assert output.max() <= 300
    assert np.max(np.diff(output)) <= 6 + 1e-12


def test_supplied_p0_is_first_sample_and_later_ramp_is_enforced():
    output = load_following([200, 300, 300], 100, 300, 10, 10, p0=150)
    assert output[0] == pytest.approx(150)
    assert np.diff(output)[0] <= 10 + 1e-12


def test_upward_and_downward_ramps_are_separately_limited():
    target = [100, 200, 200, 100, 100]
    output = load_following(target, 0, 300, ramp_up=5, ramp_down=3, dt=2)
    assert np.max(np.diff(output)) <= 10 + 1e-12
    assert np.min(np.diff(output)) >= -6 - 1e-12


def test_zero_ramp_holds_after_initial_sample():
    output = load_following([100, 200, 50], 0, 300, 0, 0)
    assert np.allclose(output, 100)


def test_nondefault_timestep():
    output = load_following([100, 200], 0, 300, 5, 5, dt=2)
    assert output[1] == pytest.approx(110)


@pytest.mark.parametrize("target", [[], np.array([[1, 2]])])
def test_rejects_empty_or_non_1d_target(target):
    with pytest.raises(ValueError):
        load_following(target, 0, 300, 5, 5)


@pytest.mark.parametrize("target", [[1, np.nan], [1, np.inf]])
def test_rejects_nonfinite_target(target):
    with pytest.raises(ValueError):
        load_following(target, 0, 300, 5, 5)


@pytest.mark.parametrize("kwargs", [
    {"p_min": -1, "p_max": 300, "ramp_up": 1, "ramp_down": 1},
    {"p_min": 200, "p_max": 100, "ramp_up": 1, "ramp_down": 1},
    {"p_min": 0, "p_max": 300, "ramp_up": -1, "ramp_down": 1},
    {"p_min": 0, "p_max": 300, "ramp_up": 1, "ramp_down": 1, "dt": 0},
])
def test_rejects_invalid_dispatch_parameters(kwargs):
    with pytest.raises(ValueError):
        load_following([100, 200], **kwargs)


def test_metrics_reject_mismatched_empty_and_nonfinite_arrays():
    with pytest.raises(ValueError): metrics([], [])
    with pytest.raises(ValueError): metrics([1, 2], [1])
    with pytest.raises(ValueError): metrics([1, np.nan], [1, 2])
    with pytest.raises(ValueError): metrics([1], [1], dt=0)


def test_metric_hand_calculation_and_target_deviation_names():
    result = metrics([100, 200], [120, 180], p_rated=300, dt=30, p_min=100)
    assert result["Energy_MWh"] == pytest.approx(150.0)
    assert result["Capacity_factor_%"] == pytest.approx(50.0)
    assert result["Target_shortfall_energy_MWh"] == pytest.approx(10.0)
    assert result["Target_overproduction_energy_MWh"] == pytest.approx(10.0)
    assert result["Unmet_energy_MWh"] == result["Target_shortfall_energy_MWh"]


def test_thermal_conversion_is_constant_ratio():
    assert thermal_from_electrical([0, 300]) == pytest.approx([0, 870])


def test_baseline_scenario_invariants():
    target = np.linspace(105, 300, cfg.N_STEPS)
    for case in cfg.CASES.values():
        ramp = case["ramp_frac"] * cfg.P_E_RATED
        output = load_following(target, case["p_min_frac"] * cfg.P_E_RATED,
                                cfg.P_E_RATED, ramp, ramp, dt=cfg.DT_MIN)
        assert np.all(output >= case["p_min_frac"] * cfg.P_E_RATED - 1e-9)
        assert np.all(output <= cfg.P_E_RATED + 1e-9)
        assert np.max(np.abs(np.diff(output))) <= ramp * cfg.DT_MIN + 1e-9
