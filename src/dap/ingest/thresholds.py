"""Reference tables: FEMA per-capita impact indicators and CPI-U.

- `data/reference/pc_thresholds.csv`: built by `scripts/build_pc_thresholds.py` from Federal
  Register notices (every row cites its notice).
- `data/reference/cpi_u.csv`: annual-average CPI-U (BLS CUUR0000SA0, all items, U.S. city
  average, not seasonally adjusted), fetched from FRED series CPIAUCNS by `build_cpi()`.

Run `python -m dap.ingest.thresholds` to refresh the CPI table and print a summary.
"""

from __future__ import annotations

from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import requests

REF = Path(__file__).resolve().parents[3] / "data" / "reference"
THRESHOLDS_CSV = REF / "pc_thresholds.csv"
CPI_CSV = REF / "cpi_u.csv"
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS"
BASE_YEAR = 2025


def fiscal_year(date) -> pd.Series | int:
    """Federal fiscal year: FY N runs from 1 Oct of N-1 to 30 Sep of N."""
    d = pd.to_datetime(date)
    if isinstance(d, pd.Timestamp):
        return d.year + (d.month >= 10)
    d = pd.Series(d)
    return d.dt.year + (d.dt.month >= 10).astype(int)


def load_thresholds() -> pd.DataFrame:
    return pd.read_csv(THRESHOLDS_CSV, dtype={"fiscal_year": int})


def threshold_wide() -> pd.DataFrame:
    """One row per fiscal year, with `statewide` and `countywide` columns in nominal $ per capita."""
    t = load_thresholds()
    return t.pivot(index="fiscal_year", columns="kind", values="value")


def threshold_for(date, kind: str = "statewide") -> pd.Series | float:
    """Indicator in force for a date (or a Series of dates), looked up by fiscal year.

    From FY2024 on, FEMA applies the indicator by incident start date; before that it was
    the declaration date. Pass whichever date fits the request.
    """
    tw = threshold_wide()[kind]
    fy = fiscal_year(date)
    if isinstance(fy, int | np.integer):
        return float(tw.get(fy, np.nan))
    return fy.map(tw).astype(float)


def build_cpi() -> pd.DataFrame:
    """Download monthly CPI-U from FRED and write annual averages to `cpi_u.csv`."""
    r = requests.get(FRED_URL, timeout=60)
    r.raise_for_status()
    m = pd.read_csv(StringIO(r.text), parse_dates=["observation_date"], na_values=["."])
    m = m.rename(columns={"observation_date": "date", "CPIAUCNS": "cpi"})
    m["year"] = m.date.dt.year
    a = (m.dropna(subset=["cpi"]).groupby("year")
         .agg(cpi_u=("cpi", "mean"), n_months=("cpi", "size")).reset_index())
    a = a[a.year >= 1970]
    a["cpi_u"] = a.cpi_u.round(3)
    a["note"] = ""
    a.loc[a.n_months < 12, "note"] = "partial year: mean of available months"
    a.loc[a.year == 2025, "note"] = "Oct 2025 not published by BLS (lapse in appropriations); mean of 11 months"
    a["source"] = "BLS CUUR0000SA0 via FRED CPIAUCNS"
    a.to_csv(CPI_CSV, index=False)
    return a


def load_cpi() -> pd.Series:
    """Annual-average CPI-U indexed by calendar year."""
    return pd.read_csv(CPI_CSV).set_index("year")["cpi_u"]


def to_real(amount, year, base_year: int = BASE_YEAR):
    """Convert nominal dollars in `year` to `base_year` dollars (default 2025) using CPI-U."""
    cpi = load_cpi()
    if base_year not in cpi.index:
        raise KeyError(f"no CPI for base year {base_year}")
    if np.isscalar(year):
        return amount * cpi[base_year] / cpi[year]
    factor = pd.Series(year).map(cpi[base_year] / cpi).to_numpy()
    return np.asarray(amount, dtype=float) * factor


if __name__ == "__main__":
    a = build_cpi()
    print(f"CPI-U: {a.year.min()}–{a.year.max()}, {len(a)} years -> {CPI_CSV}")
    print(a.tail(4).to_string(index=False))
    tw = threshold_wide()
    print(f"\nThresholds FY{tw.index.min()}–FY{tw.index.max()}")
    print(tw.tail(5).to_string())
