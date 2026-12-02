"""Census resident population by county and state, 1980–2026 (July 1 estimates).

Sources (all U.S. Census Bureau Population Estimates Program; every file is cached in data/raw/census/):
- 1980–1989: intercensal county estimates, e8089co.txt (fixed-width, in 5-year blocks; 1980 = April census)
- 1990–1999: CO-99-8 county time series, 99c8_00.txt (Block 1, total population; 2 corrupted county
  lines filled as state total minus the state's other counties)
- 2000–2009: intercensal county estimates, co-est00int-tot.csv
- 2010–2019: 2010–2020 intercensal county estimates, cc-est2020int-agesex-SS.csv (one file per state)
- 2020–2025: Vintage 2025 county estimates, co-est2025-alldata.csv
- 2026: not yet published (Vintage 2026 is released from late December 2026), so 2025 is carried forward
  and flagged `carried_forward`.

State totals are sums of their counties. Output:
  data/interim/population_county.parquet  (fips, state_fips, year, pop, source, carried_forward)
  data/interim/population_state.parquet   (state_fips, state, year, pop, source, carried_forward)

Run with `python -m dap.ingest.population`.
"""

from __future__ import annotations

import io
import re
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw" / "census"
OUT_COUNTY = ROOT / "data" / "interim" / "population_county.parquet"
OUT_STATE = ROOT / "data" / "interim" / "population_state.parquet"

B = "https://www2.census.gov/programs-surveys/popest"
URLS = {
    "1980s": f"{B}/tables/1980-1990/counties/totals/e8089co.txt",
    "1990s": f"{B}/tables/1990-2000/counties/totals/99c8_00.txt",
    "2000s": f"{B}/datasets/2000-2010/intercensal/county/co-est00int-tot.csv",
    "2010s_dir": f"{B}/datasets/2010-2020/intercensal/county/asrh/",
    "2020s": f"{B}/datasets/2020-2025/counties/totals/co-est2025-alldata.csv",
}
LAST_PUBLISHED_YEAR = 2025
END_YEAR = 2026

STATE_FIPS = {
    1: "AL", 2: "AK", 4: "AZ", 5: "AR", 6: "CA", 8: "CO", 9: "CT", 10: "DE", 11: "DC", 12: "FL",
    13: "GA", 15: "HI", 16: "ID", 17: "IL", 18: "IN", 19: "IA", 20: "KS", 21: "KY", 22: "LA",
    23: "ME", 24: "MD", 25: "MA", 26: "MI", 27: "MN", 28: "MS", 29: "MO", 30: "MT", 31: "NE",
    32: "NV", 33: "NH", 34: "NJ", 35: "NM", 36: "NY", 37: "NC", 38: "ND", 39: "OH", 40: "OK",
    41: "OR", 42: "PA", 44: "RI", 45: "SC", 46: "SD", 47: "TN", 48: "TX", 49: "UT", 50: "VT",
    51: "VA", 53: "WA", 54: "WV", 55: "WI", 56: "WY",
}


def fetch(url: str) -> bytes:
    RAW.mkdir(parents=True, exist_ok=True)
    dest = RAW / url.rsplit("/", 1)[-1]
    if not dest.exists():
        r = requests.get(url, timeout=300)
        r.raise_for_status()
        dest.write_bytes(r.content)
    return dest.read_bytes()


def _frame(fips, year, pop, source) -> pd.DataFrame:
    return pd.DataFrame({"fips": fips, "year": year, "pop": pop, "source": source})


def county_1980s() -> pd.DataFrame:
    """Parse e8089co.txt by tokens: '<5-digit FIPS> <name> <5 integers>'. Long names wrap, so a
    FIPS line without numbers takes them from the next line ('<indent><rest of name> <5 integers>')."""
    num5 = r"\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*$"
    full, cont = re.compile(r"^(\d{5}) .*?" + num5), re.compile(r"^\s+\S.*?" + num5)
    rows, years, pending = [], None, None
    for line in fetch(URLS["1980s"]).decode("latin-1").splitlines():
        if line.startswith("Code  Area Name"):
            years = [int(y) for y in line.split()[3:]]
            pending = None
            continue
        if m := full.match(line):
            fips, vals, pending = int(m.group(1)), m.groups()[1:], None
        elif pending is not None and (m := cont.match(line)):
            fips, vals, pending = pending, m.groups(), None
        else:
            pending = int(line[:5]) if re.match(r"^\d{5} \S", line) else None
            continue
        rows += [(fips, y, int(v)) for y, v in zip(years, vals, strict=True)]
    df = pd.DataFrame(rows, columns=["fips", "year", "pop"])
    if df.duplicated(["fips", "year"]).any():
        raise ValueError("1980s file: duplicate county-years")
    return _frame(df.fips, df.year, df["pop"], "census_intercensal_1980s")


def county_1990s() -> pd.DataFrame:
    """Block 1 of 99c8_00.txt. Two county lines in the Census file are corrupted (NUL bytes cut off
    Sevier Co., UT 49041 and Windsor Co., VT 50027). Each is the only bad county in its state, so it is
    filled exactly as the state total minus the state's other counties (source '..._residual')."""
    rows, states, listed, in_block = [], {}, {}, False
    years = list(range(1999, 1989, -1))  # July 1999 ... July 1990; the 11th column is the April 1990 base
    for line in fetch(URLS["1990s"]).decode("latin-1").splitlines():
        if line.startswith("Block 1"):
            in_block = True
            continue
        if line.startswith("Block 2"):
            break
        if not in_block:
            continue
        if h := re.match(r"^1\s+(\d{2})(\d{3})?\s", line):
            st = int(h.group(1))
            if h.group(2):
                listed.setdefault(st, set()).add(st * 1000 + int(h.group(2)))
        m = re.match(r"^1\s+(\d{2})(\d{3})?\s+((?:[\d,]+\s+){11})", line)
        if not m:
            continue
        vals = [int(v.replace(",", "")) for v in m.group(3).split()][:10]
        if m.group(2):
            fips = int(m.group(1) + m.group(2))
            rows += [(fips, y, v, "census_co-99-8") for y, v in zip(years, vals, strict=True)]
        else:
            states[int(m.group(1))] = dict(zip(years, vals, strict=True))
    df = pd.DataFrame(rows, columns=["fips", "year", "pop", "source"])
    fills = []
    for st, fipses in listed.items():
        missing = fipses - set(df.fips)
        if not missing:
            continue
        if len(missing) > 1 or st not in states:
            raise ValueError(f"cannot fill state {st}: missing {sorted(missing)}")
        got = df[df.fips // 1000 == st].groupby("year")["pop"].sum()
        (f,) = missing
        fills += [(f, y, states[st][y] - got[y], "census_co-99-8_residual") for y in years]
    df = pd.concat([df, pd.DataFrame(fills, columns=df.columns)], ignore_index=True)
    return _frame(df.fips, df.year, df["pop"], df.source)


def county_2000s() -> pd.DataFrame:
    d = pd.read_csv(io.BytesIO(fetch(URLS["2000s"])), encoding="latin-1")
    d = d[d.SUMLEV == 50]
    long = d.melt(id_vars=["STATE", "COUNTY"], value_vars=[f"POPESTIMATE{y}" for y in range(2000, 2010)],
                  var_name="y", value_name="pop")
    return _frame(long.STATE * 1000 + long.COUNTY, long.y.str[-4:].astype(int), long["pop"],
                  "census_intercensal_2000s")


def county_2010s() -> pd.DataFrame:
    frames = []
    for st in sorted(STATE_FIPS):
        url = f"{URLS['2010s_dir']}cc-est2020int-agesex-{st:02d}.csv"
        d = pd.read_csv(io.BytesIO(fetch(url)), encoding="latin-1",
                        usecols=["SUMLEV", "STATE", "COUNTY", "YEAR", "POPESTIMATE"])
        d = d[(d.SUMLEV == 50) & d.YEAR.between(2, 11)]  # 2 = July 2010 ... 11 = July 2019
        frames.append(_frame(d.STATE * 1000 + d.COUNTY, d.YEAR + 2008, d.POPESTIMATE,
                             "census_intercensal_2010s"))
    return pd.concat(frames, ignore_index=True)


def county_2020s() -> pd.DataFrame:
    d = pd.read_csv(io.BytesIO(fetch(URLS["2020s"])), encoding="latin-1")
    d = d[d.SUMLEV == 50]
    cols = [f"POPESTIMATE{y}" for y in range(2020, LAST_PUBLISHED_YEAR + 1)]
    long = d.melt(id_vars=["STATE", "COUNTY"], value_vars=cols, var_name="y", value_name="pop")
    return _frame(long.STATE * 1000 + long.COUNTY, long.y.str[-4:].astype(int), long["pop"],
                  "census_vintage2025")


def build_county() -> pd.DataFrame:
    c = pd.concat([county_1980s(), county_1990s(), county_2000s(), county_2010s(), county_2020s()],
                  ignore_index=True)
    c["state_fips"] = c.fips // 1000
    c = c[c.state_fips.isin(STATE_FIPS) & (c.fips % 1000 != 0)]
    c["carried_forward"] = False
    last = c[c.year == LAST_PUBLISHED_YEAR]
    extra = [last.assign(year=y, carried_forward=True) for y in range(LAST_PUBLISHED_YEAR + 1, END_YEAR + 1)]
    c = pd.concat([c, *extra], ignore_index=True)
    if c.duplicated(["fips", "year"]).any():
        raise ValueError("duplicate county-year rows")
    return c.sort_values(["fips", "year"]).reset_index(drop=True)[
        ["fips", "state_fips", "year", "pop", "source", "carried_forward"]]


def build_state(county: pd.DataFrame) -> pd.DataFrame:
    s = (county.groupby(["state_fips", "year"])
         .agg(pop=("pop", "sum"), source=("source", "first"), carried_forward=("carried_forward", "all"))
         .reset_index())
    s.insert(1, "state", s.state_fips.map(STATE_FIPS))
    return s


def main() -> None:
    c = build_county()
    s = build_state(c)
    OUT_COUNTY.parent.mkdir(parents=True, exist_ok=True)
    c.to_parquet(OUT_COUNTY, index=False)
    s.to_parquet(OUT_STATE, index=False)
    us = s.groupby("year")["pop"].sum()
    print(f"county rows {len(c):,}; counties per year {c.groupby('year').fips.nunique().agg(['min', 'max']).tolist()}")
    print(f"state rows {len(s):,}; US total 1980 {us[1980]:,}, 2000 {us[2000]:,}, 2025 {us[2025]:,}")


if __name__ == "__main__":
    main()
