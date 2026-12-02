"""Pinned estimates for the P13 approval models. If the data or specification changes on purpose,
update these values and note why in CLAUDE.md."""

import numpy as np
import pandas as pd
import pytest

from dap.build import politics as po
from dap.models import approval as ap


def test_drop_no_variation_iterates():
    w = pd.DataFrame({"approved": [1, 1, 0, 1, 0, 1], "a": ["x", "x", "y", "y", "z", "z"],
                      "b": ["p", "q", "q", "q", "r", "r"]})
    out, dropped = ap.drop_no_variation(w, ["a", "b"])
    assert dropped["a"] == ["x"] and dropped["b"] == ["p"] or set(dropped["a"]) == {"x"}
    assert all(out.groupby(c).approved.nunique().gt(1).all() for c in ["a", "b"])


needs = pytest.mark.skipif(not po.OUT.exists(), reason="run make build first")


@pytest.fixture(scope="module")
def res():
    return ap.run()


@needs
def test_pooled_sample(res):
    a = res["pooled"].attrs
    assert a["n_sample"] == 1954 and a["n"] == 1924
    assert set(a["dropped"]["state"]) == {"DC", "NV"} and a["dropped"]["hazard_group"] == ["drought"]


@needs
@pytest.mark.parametrize("var,ame,tol", [
    ("log_dmg_ratio", 6.69, 0.05), ("log_deaths", 5.24, 0.05), ("gov_copartisan", 3.29, 0.05),
    ("swing", -5.17, 0.05), ("state_won_by_pres_party", 1.97, 0.05), ("pres_election_year", -1.64, 0.05),
])
def test_pinned_pooled_ame(res, var, ame, tol):
    assert res["pooled"].loc[var, "ame_pp"] == pytest.approx(ame, abs=tol)


@needs
def test_damage_dominates_and_lpm_agrees(res):
    p, lpm = res["pooled"], res["lpm"]
    assert p.loc["log_dmg_ratio", "p"] < 1e-6
    for v in ap.POLITICAL:
        assert np.sign(p.loc[v, "ame_pp"]) == np.sign(lpm.loc[v, "ame_pp"]) or abs(p.loc[v, "ame_pp"]) < 1


@needs
def test_by_admin_multiple_testing(res):
    b = res["by_admin"]
    pol = b[b.index.isin(ap.POLITICAL)]
    assert len(pol) == 29          # 5 variables x 6 administrations, minus election year under Trump II
    assert (pol.p_holm >= pol.p).all() and (pol.q_bh >= pol.p).all()
    assert (pol.q_bh > 0.05).all()  # nothing survives FDR correction


@needs
def test_predicted_curves_rise_with_damage_and_match_ame_sign():
    w = ap.sample()
    m, used, _ = ap.fit_logit(w, ["state", "hazard_group", "admin"])
    r = np.array([0.01, 0.1, 1, 10, 100])
    for v, sign in [("swing", -1), ("gov_copartisan", 1)]:
        c = ap.predicted_curves(m, used, v, r, draws=200)
        for g in (0, 1):
            p = c[c.group == g].p.to_numpy()
            assert (np.diff(p) > 0).all()
        assert ((c.lo <= c.p) & (c.p <= c.hi)).all()
        gap = c[c.group == 1].p.to_numpy() - c[c.group == 0].p.to_numpy()
        assert (np.sign(gap) == sign).all()


@needs
def test_adjusted_by_admin():
    w = ap.sample()
    m, used, _ = ap.fit_logit(w, ["state", "hazard_group", "admin"])
    a = ap.adjusted_by_admin(m, used, draws=200)
    assert list(a.index) == ap.ADMINS
    assert ((a.lo <= a.p) & (a.p <= a.hi)).all()
    assert a.loc["Trump II", "p"] == pytest.approx(0.766, abs=0.003)
    assert a.loc["Obama", "p"] == pytest.approx(0.864, abs=0.003)
