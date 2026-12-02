import pandas as pd
import pytest

from dap.ingest import elections as el

I = el.INTERIM
pytestmark = pytest.mark.skipif(not (I / "governors.parquet").exists(), reason="run python -m dap.ingest.elections")


@pytest.fixture(scope="module")
def gov():
    return pd.read_parquet(I / "governors.parquet")


def test_pres_margins_known_results():
    m = pd.read_parquet(I / "pres_margins.parquet")
    assert len(m) == 51 * 13 and m.margin_dr.notna().all()
    k = m.set_index(["state", "year"]).margin_dr
    assert k["FL", 2000] == pytest.approx(-0.01, abs=0.01)     # Bush by 537 votes
    assert k["PA", 2020] == pytest.approx(1.16, abs=0.02)
    assert k["GA", 2020] == pytest.approx(0.24, abs=0.02)
    assert k["WI", 2016] == pytest.approx(-0.77, abs=0.02)
    assert k["PA", 2024] == pytest.approx(-1.71, abs=0.02)
    assert k["DC", 2024] > 80


def test_presidents_contiguous():
    p = el.presidents()
    assert (p.start.iloc[1:].to_numpy() == p.end.iloc[:-1].to_numpy()).all()
    assert set(p.party) == {"D", "R"}


def test_governor_coverage_no_gaps_or_overlaps(gov):
    assert set(gov.party) <= {"D", "R", "I"}
    for st, g in gov.groupby("state"):
        g = g.sort_values("start")
        assert g.start.iloc[0] <= pd.Timestamp("1980-01-01"), st
        assert g.end.iloc[-1] >= pd.Timestamp("2026-12-31"), st
        assert (g.start.iloc[1:].to_numpy() == g.end.iloc[:-1].to_numpy()).all(), st
    assert gov.state.nunique() == 51


@pytest.mark.parametrize("year,R,D,I", [
    # Feb 1 each year; NGA / news tallies. 2018 already reflects NJ (Murphy, D, from 2018-01-16)
    # and WV (Justice R from 2017-08-03); 2013 has Chafee (RI) still independent.
    (2012, 29, 20, 1), (2013, 30, 19, 1), (2014, 29, 21, 0), (2015, 31, 18, 1), (2017, 33, 16, 1),
    (2018, 33, 16, 1), (2019, 27, 23, 0), (2020, 26, 24, 0), (2021, 27, 23, 0), (2022, 28, 22, 0),
    (2023, 26, 24, 0), (2024, 27, 23, 0), (2025, 27, 23, 0), (2026, 26, 24, 0),
    # CSPP years (calendar-year coding)
    (1981, 23, 27, 0), (1995, 30, 19, 1), (2001, 29, 19, 2), (2009, 22, 28, 0), (2011, 29, 20, 1),
])
def test_governor_party_counts(gov, year, R, D, I):
    st = pd.Series(sorted(s for s in gov.state.unique() if s != "DC"))
    p = el.governor_party_on(gov, st, pd.Series([pd.Timestamp(f"{year}-02-01")] * len(st)))
    assert p.notna().all()
    assert (p.eq("R").sum(), p.eq("D").sum(), p.eq("I").sum()) == (R, D, I)


def test_governor_overrides(gov):
    on = lambda st, d: el.governor_party_on(gov, pd.Series([st]), pd.Series([pd.Timestamp(d)])).iloc[0]
    assert on("WV", "2017-05-01") == "D" and on("WV", "2017-09-01") == "R"
    assert on("RI", "2013-03-01") == "I" and on("RI", "2014-03-01") == "D"
    assert on("AK", "2016-06-01") == "I"       # Bill Walker
    assert on("MN", "2000-06-01") == "I"       # Jesse Ventura
    assert on("DC", "2020-06-01") == "D"


def test_senate_delegation():
    s = pd.read_parquet(I / "senate_delegation.parquet")
    n = s.sen_d + s.sen_r + s.sen_i
    assert (n >= 2).all()
    c117 = s[s.congress == 117]
    assert c117.sen_i.sum() == 2 and (c117.sen_d.sum() + c117.sen_i.sum()) >= 50
    assert s.groupby("congress").state.nunique().eq(50).all()   # DC has no senators


def test_senate_committees():
    c = pd.read_parquet(I / "senate_committees.parquet").set_index(["state", "congress"])
    sums = c.groupby(level="congress")[["sen_on_approps", "sen_on_hsgac", "sen_on_epw"]].sum()
    assert sums.sen_on_approps.between(25, 32).all()
    assert sums.sen_on_hsgac.between(12, 20).all()
    assert sums.sen_on_epw.between(15, 23).all()
    assert c.loc[("ME", 109), "sen_on_hsgac"]      # Collins chaired HSGAC
    assert c.loc[("MI", 118), "sen_on_hsgac"]      # Peters chaired HSGAC
    assert c.loc[("VT", 117), "sen_on_approps"]    # Leahy chaired Appropriations
