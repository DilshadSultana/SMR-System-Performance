import numpy as np
import pytest

from smr_dispatch import config as cfg
from smr_dispatch.dispatch import (constraint_report, load_following, required_ramp,
                                   thermal_from_electrical)


def test_output_stays_inside_bounds():
    out = load_following([50, 400, 400, 50], 120, 300, 1000, 1000)
    assert out.min() == pytest.approx(120) and out.max() == pytest.approx(300)


def test_start_convention_without_p0():
    assert load_following([50, 300, 300], 120, 300, 6, 6)[0] == pytest.approx(120)


def test_supplied_p0_is_first_sample_and_ramp_applies_after():
    out = load_following([200, 300, 300], 100, 300, 10, 10, p0=150)
    assert out[0] == pytest.approx(150) and out[1] - out[0] == pytest.approx(10)


def test_p0_outside_bounds_is_clipped():
    assert load_following([200, 200], 100, 300, 5, 5, p0=999)[0] == pytest.approx(300)


def test_up_and_down_ramps_are_independent():
    out = load_following([100, 200, 200, 200, 100, 100, 100, 100], 0, 300,
                         ramp_up=5, ramp_down=3, dt=2)
    d = np.diff(out)
    assert d.max() == pytest.approx(10) and d.min() == pytest.approx(-6)


def test_zero_ramp_freezes_output_after_first_sample():
    assert np.allclose(load_following([100, 200, 50], 0, 300, 0, 0), 100)


def test_step_response_is_a_straight_line():
    # analytical benchmark: a step from 120 to 300 at 3 MW/min takes (300-120)/3 = 60 min
    target = np.r_[np.full(5, 120.0), np.full(100, 300.0)]
    out = load_following(target, 120, 300, 3, 3)
    assert out[5] == pytest.approx(123.0)
    first_full = int(np.argmax(out >= 300 - 1e-9))
    assert first_full - 4 == 60            # index 4 is the last sample at 120 MW
    assert np.allclose(np.diff(out[4:first_full + 1]), 3.0)


def test_required_ramp_is_exact_threshold():
    # analytical benchmark: following is perfect at the required ramp, imperfect just below it
    rng = np.random.default_rng(1)
    target = 200 + np.cumsum(rng.normal(0, 2, 300))
    target = np.clip(target, 120, 300)
    r = required_ramp(target, 120, 300)
    perfect = load_following(target, 120, 300, r * (1 + 1e-9), r * (1 + 1e-9))
    assert np.allclose(perfect, np.clip(target, 120, 300))
    worse = load_following(target, 120, 300, r * 0.9, r * 0.9)
    assert not np.allclose(worse, np.clip(target, 120, 300))


def test_nondefault_time_step():
    assert load_following([100, 200], 0, 300, 5, 5, dt=2)[1] == pytest.approx(110)


@pytest.mark.parametrize("target", [[], [[1, 2]], [1, np.nan], [1, np.inf]])
def test_bad_target_rejected(target):
    with pytest.raises(ValueError):
        load_following(target, 0, 300, 5, 5)


@pytest.mark.parametrize("kw", [
    dict(p_min=-1, p_max=300, ramp_up=1, ramp_down=1),
    dict(p_min=200, p_max=100, ramp_up=1, ramp_down=1),
    dict(p_min=0, p_max=300, ramp_up=-1, ramp_down=1),
    dict(p_min=0, p_max=300, ramp_up=1, ramp_down=-1),
    dict(p_min=0, p_max=300, ramp_up=1, ramp_down=1, dt=0),
    dict(p_min=0, p_max=300, ramp_up=1, ramp_down=1, p0=float("nan")),
])
def test_bad_parameters_rejected(kw):
    with pytest.raises(ValueError):
        load_following([100, 200], **kw)


def test_constraint_report_counts_each_cause():
    # bounded target: 100 100 300 300 300 100 100 ; output: 100 100 150 200 250 200 150
    target = np.array([100, 100, 300, 300, 300, 50, 50.0])
    out = load_following(target, 100, 300, 50, 50)
    assert out.tolist() == [100, 100, 150, 200, 250, 200, 150]
    rep = constraint_report(out, target, 100, 300, 50, 50)
    assert rep["Ramp_up_limited_steps"] == 3
    assert rep["Ramp_down_limited_steps"] == 2
    assert rep["Floor_clipped_steps"] == 2
    assert rep["Ceiling_clipped_steps"] == 0


def test_constraint_report_is_zero_when_nothing_binds():
    target = np.linspace(150, 200, 50)
    out = load_following(target, 100, 300, 5, 5)
    rep = constraint_report(out, target, 100, 300, 5, 5)
    assert rep["Ramp_up_limited_steps"] == rep["Ramp_down_limited_steps"] == 0


def test_thermal_conversion_constant_ratio():
    assert thermal_from_electrical([0, 300]) == pytest.approx([0, 870])


def test_piecewise_bwrx_reference_50_to_100_takes_85_minutes():
    from smr_dispatch.dispatch import piecewise_step
    bands = ((0.50, 0.90, 0.005), (0.90, 1.00, 0.020))
    assert piecewise_step(150.0, 300.0, 85.0, bands) == pytest.approx(300.0)
    assert piecewise_step(150.0, 300.0, 84.0, bands) == pytest.approx(294.0)


def test_piecewise_bwrx_reverse_100_to_50_takes_85_minutes():
    from smr_dispatch.dispatch import piecewise_step
    bands = ((0.50, 0.90, 0.005), (0.90, 1.00, 0.020))
    assert piecewise_step(300.0, 150.0, 85.0, bands, direction="down") == pytest.approx(150.0)
    assert piecewise_step(300.0, 150.0, 82.0, bands, direction="down") == pytest.approx(154.5)


def test_piecewise_step_allocates_time_across_band_boundary():
    from smr_dispatch.dispatch import piecewise_step
    bands = ((0.50, 0.90, 0.005), (0.90, 1.00, 0.020))
    # 82 min = 80 min to 90% plus 2 min at 2%/min.
    assert piecewise_step(150.0, 300.0, 82.0, bands) == pytest.approx(282.0)


def test_piecewise_tracker_respects_floor_and_maximum():
    from smr_dispatch.dispatch import load_following_piecewise
    bands = ((0.50, 0.90, 0.005), (0.90, 1.00, 0.020))
    p = load_following_piecewise([50, 300, 300, 0], 150, 300, bands)
    assert p.min() >= 150 and p.max() <= 300
    assert p[0] == pytest.approx(150)


def test_initial_state_contributes_to_required_ramp():
    from smr_dispatch.dispatch import required_ramp_asymmetric
    result = required_ramp_asymmetric([200, 210], 150, 300, dt=10, p0=150)
    assert result["Required_ramp_up_MW_per_min"] == pytest.approx(5)
    assert result["Required_ramp_down_MW_per_min"] == pytest.approx(0)


def test_part_load_efficiency_scenarios_are_monotonic_and_rated_point_fixed():
    from smr_dispatch.dispatch import part_load_thermal_input
    p = np.array([150.0, 225.0, 300.0])
    baseline = part_load_thermal_input(p, penalty=0.0)
    conservative = part_load_thermal_input(p, penalty=0.10)
    assert conservative[0] > baseline[0]
    assert conservative[1] > baseline[1]
    assert conservative[2] == pytest.approx(baseline[2])


def test_piecewise_bands_must_be_contiguous():
    from smr_dispatch.dispatch import piecewise_step
    with pytest.raises(ValueError):
        piecewise_step(150, 300, 10, ((0.5, 0.8, 0.005), (0.9, 1.0, 0.02)))


def test_piecewise_envelope_must_cover_operating_bounds():
    from smr_dispatch.dispatch import load_following_piecewise
    with pytest.raises(ValueError, match="cover operating bounds"):
        load_following_piecewise(
            [150.0, 250.0], 120.0, 300.0,
            ((0.50, 0.90, 0.005), (0.90, 1.00, 0.02)),
        )


def test_piecewise_step_rejects_state_outside_envelope():
    from smr_dispatch.dispatch import piecewise_step
    with pytest.raises(ValueError, match="inside ramp envelope"):
        piecewise_step(100.0, 200.0, 10.0,
                       ((0.50, 0.90, 0.005), (0.90, 1.00, 0.02)))


def test_piecewise_up_and_down_envelopes_can_differ():
    from smr_dispatch.dispatch import load_following_piecewise
    up = ((0.50, 1.00, 0.010),)
    down = ((0.50, 1.00, 0.005),)
    out = load_following_piecewise([200.0, 230.0, 200.0], 150.0, 300.0,
                                   up, down, dt=10.0, p0=200.0)
    assert out.tolist() == pytest.approx([200.0, 230.0, 215.0])


def test_required_ramp_rejects_invalid_bounds():
    from smr_dispatch.dispatch import required_ramp_asymmetric
    with pytest.raises(ValueError, match="need 0 <= p_min <= p_max"):
        required_ramp_asymmetric([150.0, 180.0], 200.0, 100.0)


def test_piecewise_constraint_report_counts_up_and_down_limit_events():
    from smr_dispatch.dispatch import (constraint_report_piecewise,
                                       load_following_piecewise)
    bands = ((0.50, 0.90, 0.005), (0.90, 1.00, 0.020))
    target = np.array([150.0] + [300.0] * 100 + [150.0])
    p = load_following_piecewise(target, 150.0, 300.0, bands)
    report = constraint_report_piecewise(p, target, 150.0, 300.0)
    assert report["Ramp_up_limited_steps"] > 0
    assert report["Ramp_down_limited_steps"] == 1
    assert report["Floor_clipped_steps"] == 0


@pytest.mark.parametrize("direction", ["up", "down"])
def test_piecewise_cross_band_time_budget_matches_closed_form(direction):
    from smr_dispatch.dispatch import piecewise_step
    bands = ((0.50, 0.90, 0.005), (0.90, 1.00, 0.020))
    # 80% to 95%: 30 MW / 1.5 MW/min + 15 MW / 6 MW/min = 22.5 min.
    if direction == "up":
        actual = piecewise_step(240.0, 285.0, 22.5, bands, direction="up")
        expected = 285.0
    else:
        actual = piecewise_step(285.0, 240.0, 22.5, bands, direction="down")
        expected = 240.0
    assert actual == pytest.approx(expected)


def test_asymmetric_required_ramp_reports_both_directions_with_initial_state():
    from smr_dispatch.dispatch import required_ramp_asymmetric
    result = required_ramp_asymmetric([220.0, 210.0, 240.0, 230.0],
                                      150.0, 300.0, dt=2.0, p0=200.0)
    assert result["Required_ramp_up_MW_per_min"] == pytest.approx(15.0)
    assert result["Required_ramp_down_MW_per_min"] == pytest.approx(5.0)
