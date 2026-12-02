"""P17 timing model: competing-outcomes estimator, episode construction and pinned estimates."""

import numpy as np
import pandas as pd
import pytest
from lifelines import AalenJohansenFitter

from dap.build import politics as po
from dap.models import timing as tm

HAVE_DATA = po.OUT.exists()
needs_data = pytest.mark.skipif(not HAVE_DATA, reason="analysis table not built")


def test_aalen_johansen_without_censoring_is_raw_shares():
    stop = pd.Series([1, 2, 2, 3, 5, 8])
    event = pd.Series([1, 2, 1, 1, 2, 1])
    cif = tm.aalen_johansen(stop, event, pd.Series(np.zeros(6) - 1e-6))
    assert cif.approved.iloc[-1] == pytest.approx(4 / 6)
    assert cif.denied.iloc[-1] == pytest.approx(2 / 6)
    assert cif.pending.iloc[-1] == pytest.approx(0)


def test_aalen_johansen_matches_lifelines_with_censoring():
    rng = np.random.default_rng(3)
    stop = rng.integers(1, 60, 300).astype(float) + rng.random(300)   # untied, so lifelines does not jitter
    event = rng.choice([0, 1, 2], 300, p=[0.2, 0.6, 0.2])
    mine = tm.aalen_johansen(stop, event, np.full(300, -1e-6))
    aj = AalenJohansenFitter(calculate_variance=False).fit(stop, event, 1).cumulative_density_.iloc[:, 0]
    assert mine.approved.iloc[-1] == pytest.approx(aj.iloc[-1], abs=1e-9)


@needs_data
def test_episodes_split_at_inauguration():
    e = tm.episodes()
    cut, hz = e.attrs["cut"], e.attrs["horizon"]
    assert (e.entry < e.stop).all()
    assert e.request_date.max() <= cut - pd.Timedelta(days=hz)
    assert e.stop.max() <= hz
    assert e.groupby("request_number").size().max() == 2
    # a request made 2025-01-14 under Biden and denied by Trump II after 156 days
    wa = e[(e.state == "WA") & (e.request_date == "2025-01-14")]
    assert list(wa.admin) == ["Biden", "Trump II"]
    assert list(wa.event) == [0, 2]
    assert wa.stop.iloc[0] == wa.entry.iloc[1] == pytest.approx(5.5)
    # outcome events only on the last episode
    assert (e[e.crossed & (e.episode == 1)].event == 0).all()


@needs_data
def test_pinned_estimates():
    res = tm.run()
    k = res["km_admin"]
    assert k.attrs["cut"] == pd.Timestamp("2026-10-07")
    assert k.median_days.to_dict() == {"Carter": 5, "Reagan": 8, "Bush 41": 7, "Clinton": 7, "Bush 43": 11,
                                       "Obama": 12, "Trump I": 16, "Biden": 20, "Trump II": 50}
    assert int(k.loc["Trump II", "requests"]) == 70
    p = res["cox_pooled"]
    assert p.attrs["n_requests"] == 1917
    d = p[p.outcome == "decision"]
    assert d.loc["pres_election_year", "hr"] == pytest.approx(0.868, abs=0.002)
    assert d.loc["gov_copartisan", "hr"] == pytest.approx(0.987, abs=0.002)
    assert d.loc["swing", "hr"] == pytest.approx(0.907, abs=0.002)
    b = res["cox_by_admin"]
    pol = b[b.index.isin(tm.POLITICAL) & (b.outcome == "decision")]
    assert len(pol) == 28 and (pol.p < 0.05).sum() == 7 and (pol.p_holm < 0.05).sum() == 1
    assert set(b.outcome) == {"decision", "approval"}
