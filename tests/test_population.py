"""Population tables: state totals (sums of counties) must equal Census's own state rows."""

import io
import re

import pandas as pd
import pytest

from dap.ingest import population as pp

pytestmark = pytest.mark.skipif(not pp.OUT_STATE.exists(), reason="run python -m dap.ingest.population first")


@pytest.fixture(scope="module")
def s():
    return pd.read_parquet(pp.OUT_STATE).set_index(["state_fips", "year"])["pop"]


@pytest.fixture(scope="module")
def c():
    return pd.read_parquet(pp.OUT_COUNTY)


def census_state_rows() -> dict[tuple[int, int], int]:
    """State totals as printed in each Census source file."""
    out = {}
    num5 = r"\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*$"
    years = None
    for line in pp.fetch(pp.URLS["1980s"]).decode("latin-1").splitlines():
        if line.startswith("Code  Area Name"):
            years = [int(y) for y in line.split()[3:]]
        elif m := re.match(r"^(\d{2})000 .*?" + num5, line):
            out.update({(int(m.group(1)), y): int(v) for y, v in zip(years, m.groups()[1:], strict=True)})
    blk = False
    for line in pp.fetch(pp.URLS["1990s"]).decode("latin-1").splitlines():
        blk = blk or line.startswith("Block 1")
        if line.startswith("Block 2"):
            break
        if blk and (m := re.match(r"^1\s+(\d{2})\s+((?:[\d,]+\s+){11})", line)):
            vals = [int(v.replace(",", "")) for v in m.group(2).split()][:10]
            out.update({(int(m.group(1)), y): v for y, v in zip(range(1999, 1989, -1), vals, strict=True)})
    for key, yrs in [("2000s", range(2000, 2010)), ("2020s", range(2020, 2026))]:
        d = pd.read_csv(io.BytesIO(pp.fetch(pp.URLS[key])), encoding="latin-1")
        for r in d[d.SUMLEV == 40].itertuples():
            out.update({(r.STATE, y): getattr(r, f"POPESTIMATE{y}") for y in yrs})
    return {k: v for k, v in out.items() if k[0] in pp.STATE_FIPS}


def test_state_sums_match_census_state_rows(s):
    ref = census_state_rows()
    assert len(ref) == 51 * (10 + 10 + 10 + 6)
    bad = {k: (int(s[k]), v) for k, v in ref.items() if s[k] != v}
    assert not bad, list(bad.items())[:5]


def test_us_totals(s):
    us = s.groupby(level="year").sum()
    assert us[1980] == 226_542_250          # April 1980 census as printed in e8089co.txt
    assert 248e6 < us[1990] < 251e6
    assert 330e6 < us[2020] < 333e6
    assert us.loc[1980:2025].is_monotonic_increasing


def test_coverage(c):
    assert set(range(1980, 2027)) == set(c.year)
    n = c.groupby("year").fips.nunique()
    assert n.between(3139, 3145).all()
    assert c.groupby("year").state_fips.nunique().eq(51).all()
    assert (c["pop"] > 0).all()
    assert not c.duplicated(["fips", "year"]).any()


def test_2026_carried_forward(c):
    a = c[c.year == 2026].set_index("fips")["pop"]
    b = c[c.year == 2025].set_index("fips")["pop"]
    assert c.loc[c.year == 2026, "carried_forward"].all() and not c.loc[c.year < 2026, "carried_forward"].any()
    assert a.equals(b)


def test_corrupted_counties_filled(c):
    r = c[c.source == "census_co-99-8_residual"].pivot(index="year", columns="fips", values="pop")
    assert list(r.columns) == [49041, 50027]
    # digits still legible on the corrupted lines in the Census file
    assert r.loc[1996:1999, 49041].tolist() == [17584, 18037, 18435, 18645]
    assert r.loc[1996:1999, 50027].tolist() == [55085, 55164, 55367, 55454]


def test_connecticut_planning_regions_from_2020(c):
    ct = c[c.state_fips == 9]
    assert set(ct.loc[ct.year == 2019, "fips"]) == {9001, 9003, 9005, 9007, 9009, 9011, 9013, 9015}
    assert set(ct.loc[ct.year >= 2020, "fips"]) == set(range(9110, 9200, 10))
