"""Pinned estimates for the P15 PPML aid models. If the data or specification changes on purpose,
update these values and note why in CLAUDE.md."""

import numpy as np
import pandas as pd
import pytest

from dap.build import politics as po
from dap.models import aid_ppml as pp

needs = pytest.mark.skipif(not po.OUT.exists(), reason="run make build first")


def test_ppml_recovers_multiplicative_effect():
    rng = np.random.default_rng(0)
    n = 4000
    w = pd.DataFrame({"x": rng.integers(0, 2, n), "z": rng.normal(size=n),
                      "state": rng.choice(list("ABCDEFGHIJ"), n), "hz": rng.choice(["a", "b"], n)})
    mu = np.exp(1 + np.log(1.5) * w.x + 0.3 * w.z)
    w["pa_musd"] = mu * rng.gamma(2, 0.5, n)      # skewed, mean mu
    m, _ = pp.fit_ppml(w, ["hz"], terms=["x", "z"])
    assert pp.effect_table(m, ["x"]).loc["x", "pct"] == pytest.approx(50, abs=8)


@pytest.fixture(scope="module")
def res():
    return pp.run()


@needs
def test_sample(res):
    a = res["pooled"].attrs
    assert a["n"] == 1392 and a["years"] == (1999, 2026)
    assert 150 < a["total_busd"] < 175


@needs
@pytest.mark.parametrize("spec,var,pct", [
    ("pooled", "gov_copartisan", 32.9), ("pooled", "pres_election_year", 43.8), ("pooled", "swing", -18.1),
    ("trim", "gov_copartisan", 12.9), ("log_ols", "gov_copartisan", 1.2),   # re-pinned in P26 (program-flag fix)
])
def test_pinned(res, spec, var, pct):
    # The equal-weight model is sensitive to small declarations, whose PA amounts FEMA revises after the data
    # freeze (a fresh download on 2026-12-04 gave +1.4 vs +1.2); its report figure (+1%) holds either way.
    tol = 0.5 if spec == "log_ols" else 0.2
    assert res[spec].loc[var, "pct"] == pytest.approx(pct, abs=tol)


@needs
def test_damage_and_deaths_positive(res):
    p = res["pooled"]
    assert p.loc["log_dmg", "pct"] > 0 and p.loc["log_deaths", "pct"] > 0
    assert p.loc["log_dmg", "p"] < 0.001


@needs
def test_bh_survivors_are_fragile(res):
    f = res["fragility"]
    assert len(f) == 3
    assert f.k_to_lose_significance.notna().all() and (f.k_to_lose_significance <= 3).all()
