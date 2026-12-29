"""Pin the published numbers so a code change that moves them is noticed."""
import numpy as np
import pytest

from smr_dispatch import config as cfg
from smr_dispatch.dispatch import constraint_report, load_following, metrics
from smr_dispatch.profiles import BUILTIN

P = cfg.P_E_RATED


def run(profile, case):
    tgt = BUILTIN[profile]()["target_MW"].to_numpy()
    c = cfg.CASES[case]
    r = c["ramp_frac"] * P
    p = load_following(tgt, c["p_min_frac"] * P, P, r, r)
    return tgt, p, metrics(p, tgt, P, p_min=c["p_min_frac"] * P), \
        constraint_report(p, tgt, c["p_min_frac"] * P, P, r, r)


# Energy (MWh) for P1 is unchanged from release 1.0.1.
@pytest.mark.parametrize("case,energy", [("A", 4418.366), ("B", 4273.537), ("C", 4242.111), ("R", 4408.399)])
def test_p1_energy_matches_v1_0_1(case, energy):
    assert run("P1_evening_peak", case)[2]["Energy_MWh"] == pytest.approx(energy, abs=1e-3)


def test_p1_ramp_limits_bind_only_in_slow_cases():
    binding = {k: run("P1_evening_peak", k)[3]["Ramp_limited_%_of_time"] for k in cfg.CASES}
    assert binding["B"] == 0 and binding["C"] == 0
    assert binding["A"] > 0 and binding["R"] > 0


def test_p2_ramp_limits_bind_in_a_b_and_r_but_not_c():
    binding = {k: run("P2_duck_curve", k)[3]["Ramp_limited_%_of_time"] for k in cfg.CASES}
    assert binding["A"] > 0 and binding["B"] > 0 and binding["R"] > 0
    assert binding["C"] == 0


@pytest.mark.parametrize("profile", list(BUILTIN))
@pytest.mark.parametrize("case", list(cfg.CASES))
def test_trajectory_invariants(profile, case):
    _, p, _, _ = run(profile, case)
    c = cfg.CASES[case]
    assert p.min() >= c["p_min_frac"] * P - 1e-9 and p.max() <= P + 1e-9
    assert np.abs(np.diff(p)).max() <= c["ramp_frac"] * P * cfg.DT_MIN + 1e-9
