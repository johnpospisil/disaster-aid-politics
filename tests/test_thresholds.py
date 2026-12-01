import numpy as np
import pandas as pd
import pytest

from dap.ingest import thresholds as th


@pytest.fixture(scope="module")
def t():
    return th.load_thresholds()


@pytest.fixture(scope="module")
def tw():
    return th.threshold_wide()


def test_one_row_per_year_and_kind(t):
    assert not t.duplicated(["fiscal_year", "kind"]).any()


@pytest.mark.parametrize("kind,start", [("statewide", 1986), ("countywide", 2002)])
def test_years_continuous(t, kind, start):
    yrs = sorted(t.loc[t.kind == kind, "fiscal_year"])
    assert yrs[0] == start
    assert yrs == list(range(start, yrs[-1] + 1))
    assert yrs[-1] >= 2026


@pytest.mark.parametrize("kind", ["statewide", "countywide"])
def test_values_increase_over_time(tw, kind):
    s = tw[kind].dropna()
    assert s.iloc[-1] > s.iloc[0]
    # The only year-on-year fall allowed is FY2010, which followed the 2009 CPI deflation.
    falls = s[s.diff() < 0]
    assert list(falls.index) == [2010]
    assert (s.pct_change().dropna().abs() < 0.10).all()


def test_every_row_cited(t):
    assert t.citation.str.match(r"^\d+ FR \d+$").all()
    assert t.url.str.startswith("https://www.federalregister.gov/documents/").all()


def test_known_values(tw):
    # Spot checks against notices read by hand (DATA.md).
    assert tw.loc[2010, "statewide"] == 1.29   # 74 FR 51297
    assert tw.loc[2016, "statewide"] == 1.41   # 80 FR 61836, "remain at $1.41"
    assert tw.loc[2025, "statewide"] == 1.89   # 89 FR 84912
    assert tw.loc[2025, "countywide"] == 4.72  # 89 FR 84914


def test_applies_by_switches_in_fy2024(t):
    inc = t.loc[t.applies_by == "incident_start_date", "fiscal_year"]
    assert inc.min() == 2024


def test_fiscal_year_and_lookup():
    assert th.fiscal_year("2024-09-30") == 2024
    assert th.fiscal_year("2024-10-01") == 2025
    assert th.threshold_for("2024-10-15") == 1.89
    s = th.threshold_for(pd.Series(["2009-11-01", "2015-12-01"]))
    assert list(s) == [1.29, 1.41]


def test_cpi_coverage():
    cpi = th.load_cpi()
    assert set(range(1980, 2026)).issubset(cpi.index)
    assert cpi.is_monotonic_increasing or (cpi.diff().dropna() < 0).sum() <= 1  # 2009 dip


def test_to_real():
    assert th.to_real(100, 2025) == pytest.approx(100)
    cpi = th.load_cpi()
    assert th.to_real(100, 2000) == pytest.approx(100 * cpi[2025] / cpi[2000])
    out = th.to_real(np.array([1.0, 1.0]), [1990, 2025])
    assert out[0] > 1.9 and out[1] == pytest.approx(1.0)  # CPI roughly doubled 1990→2025
