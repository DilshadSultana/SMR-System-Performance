import numpy as np
import pytest

from smr_dispatch import config as cfg
from smr_dispatch.dispatch import metrics


def test_full_power_day():
    p = np.full(cfg.N_STEPS, 300.0)
    m = metrics(p, p)
    assert m["Energy_MWh"] == pytest.approx(7200) and m["Capacity_factor_%"] == pytest.approx(100)


def test_seventy_percent_day():
    p = np.full(cfg.N_STEPS, 210.0)
    assert metrics(p, p)["Energy_MWh"] == pytest.approx(5040)


def test_hand_calculated_example():
    # two 30-minute samples: 100 and 200 MW against targets 120 and 180
    m = metrics([100, 200], [120, 180], p_rated=300, dt=30, p_min=100)
    assert m["Energy_MWh"] == pytest.approx(150)
    assert m["Capacity_factor_%"] == pytest.approx(50)
    assert m["Target_shortfall_MWh"] == pytest.approx(10)
    assert m["Target_overproduction_MWh"] == pytest.approx(10)
    assert m["MAE_MW"] == pytest.approx(20) and m["RMSE_MW"] == pytest.approx(20)
    assert m["Hours_at_min"] == pytest.approx(0.5)
    assert m["Max_ramp_up_MW_per_min"] == pytest.approx(100 / 30)


def test_perfect_tracking_has_zero_error():
    p = np.array([150.0, 160.0, 170.0])
    m = metrics(p, p)
    assert m["RMSE_MW"] == 0 and m["Target_shortfall_MWh"] == 0


@pytest.mark.parametrize("args", [([], []), ([1, 2], [1]), ([1, np.nan], [1, 2]), ([400], [1])])
def test_bad_arrays_rejected(args):
    with pytest.raises(ValueError):
        metrics(*args)


@pytest.mark.parametrize("kw", [dict(dt=0), dict(p_rated=-1), dict(p_min=400)])
def test_bad_scalars_rejected(kw):
    with pytest.raises(ValueError):
        metrics([100], [100], **kw)
