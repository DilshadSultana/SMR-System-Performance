import numpy as np
import pytest

from smr_dispatch import config as cfg
from smr_dispatch.profiles import BUILTIN, profile_from_series


@pytest.mark.parametrize("name", list(BUILTIN))
def test_builtin_profile_shape_and_range(name):
    df = BUILTIN[name]()
    lo, hi = cfg.PROFILE_RANGE[name]
    assert len(df) == cfg.N_STEPS
    assert df["target_MW"].min() == pytest.approx(lo * cfg.P_E_RATED)
    assert df["target_MW"].max() == pytest.approx(hi * cfg.P_E_RATED)
    assert df["hour"].iloc[-1] < 24


def test_duck_curve_is_steeper_than_evening_peak():
    slope = {n: np.abs(np.diff(BUILTIN[n]()["target_MW"])).max() for n in BUILTIN}
    assert slope["P2_duck_curve"] > 2 * slope["P1_evening_peak"]


def test_external_series_preserves_raw_mw_without_rescaling():
    h = np.arange(0, 24, 0.25)
    y = 1000 + 400 * np.sin(h / 24 * 2 * np.pi)
    df = profile_from_series(h, y, name="measured_target")
    assert np.allclose(df.target_MW, y)
    assert df.target_MW.min() == pytest.approx(y.min())
    assert df.target_MW.max() == pytest.approx(y.max())


@pytest.mark.parametrize("h,y", [([0, 1], [1]), ([1, 0], [1, 2]), ([0, 24], [1, 2]),
                                 ([0, 12], [1, np.nan]), ([0, 1], [-1, 2])])
def test_external_series_validation(h, y):
    with pytest.raises(ValueError):
        profile_from_series(h, y)
