"""P19 robustness suite: alternative variables, and pins on the estimates the report relies on."""

import pandas as pd
import pytest

from dap.build import politics as po
from dap.models import robustness as rb

pytestmark = pytest.mark.skipif(not po.OUT.exists(), reason="analysis table not built")


@pytest.fixture(scope="module")
def d():
    return rb.prepare()


def _get(t, term):
    return t.set_index("term").loc[term]


def test_catastrophe_flag_matches_name_and_year():
    x = pd.DataFrame({"incident_name": ["HURRICANE IDA", "SEVERE STORMS ASSOC W TD IDA", "HURRICANE KATRINA",
                                        "WILDFIRES AND STRAIGHT-LINE WINDS", "WILDFIRES AND STRAIGHT-LINE WINDS",
                                        "HURRICANE RITA"],
                      "incident_begin": pd.to_datetime(["2021-08-26", "2009-11-11", "2005-08-29", "2025-01-07",
                                                        "2025-01-07", "2005-09-23"]),
                      "hazard_group": ["tropical", "flood", "tropical", "fire", "fire", "tropical"],
                      "state": ["LA", "VA", "MS", "CA", "OR", "TX"]})
    assert rb.catastrophe_flag(x).tolist() == [True, False, True, True, False, True]


def test_alternative_swing_definitions(d):
    c = rb.coverage(d)
    assert c.loc["swing5", "n"] == 312
    assert c.loc["swing3", "n"] < c.loc["swing5", "n"] < c.loc["close8", "n"] < c.loc["swing10", "n"]
    assert c.loc["catastrophe", "n"] == 70
    assert c.loc["req_2020", "n"] == 56
    # avg2 / flipped are defined for every main-sample request (margins go back to 1976)
    w = rb.ap.sample(rb.variant(d))
    assert w[["close8", "avg2", "flipped"]].notna().all().all()


def test_main_spec_reproduces_published_models(d):
    v = rb.variant(d)
    a = rb.fit("approval", v)
    assert a.n.iloc[0] == 1924 and _get(a, "gov_copartisan").est == pytest.approx(3.29, abs=0.01)
    p = rb.fit("ppml", v)
    assert p.n.iloc[0] == 1329 and _get(p, "gov_copartisan").est == pytest.approx(34.0, abs=0.1)
    t = rb.fit("timing", v)
    assert t.n.iloc[0] == 1917 and _get(t, "pres_election_year").est == pytest.approx(0.868, abs=0.001)


def test_key_robustness_findings(d):
    # approval: co-partisan governor stays at +3 to +4 pts whatever the damage measure
    for dmg in rb.DAMAGE_DEFS:
        e = _get(rb.fit("approval", rb.variant(d), dmg), "gov_copartisan")
        assert 2.5 < e.est < 4.5 and e.p < 0.1
    # PPML: the co-partisan PA gap does not survive dropping the catastrophes
    e = _get(rb.fit("ppml", rb.variant(d, sample="no_cat")), "gov_copartisan")
    assert e.est < 15 and e.p > 0.3
    # PPML: election-year PA gap does
    e = _get(rb.fit("ppml", rb.variant(d, sample="no_cat")), "pres_election_year")
    assert e.est > 25 and e.p < 0.05
    # timing: the election-year slowdown is mostly 2020
    e = _get(rb.fit("timing", rb.variant(d, sample="no_2020")), "pres_election_year")
    assert e.p > 0.05
    # swing approval gap is null under every definition
    for s in rb.SWING_DEFS:
        assert _get(rb.fit("approval", rb.variant(d, s)), "swing").p > 0.1


def test_covid_descriptive(d):
    c = rb.covid_descriptive(d).set_index(["set", "admin"])
    assert c.loc[("All requests", "Trump I"), "median_days"] == 16
    assert c.loc[("Without COVID-19", "Trump I"), "median_days"] == 21
    assert c.loc[("Without COVID-19", "Obama"), "median_days"] == c.loc[("All requests", "Obama"), "median_days"]
