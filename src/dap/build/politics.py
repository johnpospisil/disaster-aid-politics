"""Attach political variables to each request and write the analysis table.

Input: data/interim/requests_damage.parquet plus the P10 political tables.
Output: data/processed/requests_analysis.parquet (one row per request).

Variables (all measured at the request date unless stated):
- president, admin, pres_party: the president in office on the DECISION date (who decided).
  `admin_changed` flags requests made under one president and decided under the next.
- prev_election, prev_margin_dr: the state's presidential margin (D − R, points) in the most recent
  presidential election held before the request date (actual election days).
  abs_margin, swing3/swing5/swing10 (|margin| < 3/5/10 points; swing5 is the default "swing" state),
  state_won_by_pres_party: the state voted for the president's party in that election.
- gov_party, gov_copartisan: governor's party; co-partisan = same party as the president
  (independent governors count as not co-partisan). DC uses its mayor.
- pres_election_year, midterm_year (calendar year of the decision), days_to_next_election
  (from the decision date to the next federal general election).
- congress, sen_copartisan (number of the state's senators in the president's party; independents
  who caucus with Democrats count as Democrats), sen_on_approps / sen_on_hsgac / sen_on_epw
  (103rd Congress on; NaN before), sen_on_fema_committee (any of the three).

Run with `python -m dap.build.politics`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from dap.build import damage as dm
from dap.ingest import elections as el

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data" / "processed" / "requests_analysis.parquet"

ELECTION_DAYS = pd.to_datetime([
    "1976-11-02", "1978-11-07", "1980-11-04", "1982-11-02", "1984-11-06", "1986-11-04", "1988-11-08",
    "1990-11-06", "1992-11-03", "1994-11-08", "1996-11-05", "1998-11-03", "2000-11-07", "2002-11-05",
    "2004-11-02", "2006-11-07", "2008-11-04", "2010-11-02", "2012-11-06", "2014-11-04", "2016-11-08",
    "2018-11-06", "2020-11-03", "2022-11-08", "2024-11-05", "2026-11-03", "2028-11-07",
])
PRES_ELECTION_DAYS = ELECTION_DAYS[ELECTION_DAYS.year % 4 == 0]
SWING_CUTOFFS = (3, 5, 10)
ADMIN_SHORT = {
    "Jimmy Carter": "Carter", "Ronald Reagan": "Reagan", "George H. W. Bush": "Bush 41",
    "Bill Clinton": "Clinton", "George W. Bush": "Bush 43", "Barack Obama": "Obama",
    "Donald J. Trump (1st term)": "Trump I", "Joseph R. Biden": "Biden", "Donald J. Trump (2nd term)": "Trump II",
}


def president_on(dates: pd.Series) -> pd.DataFrame:
    """President in office on each date (inauguration day belongs to the incoming president).

    Dates before the first term in data/reference/presidents.csv (Carter, 20 January 1977) get no president,
    rather than the earliest one listed.
    """
    p = el.presidents()
    idx = np.searchsorted(p.start.to_numpy(), pd.to_datetime(dates).to_numpy(), side="right") - 1
    out = p.iloc[np.where(idx >= 0, idx, 0)][["president", "party"]].reset_index(drop=True)
    out.index = dates.index
    out.loc[pd.to_datetime(dates).isna().to_numpy() | (idx < 0)] = None
    return out


def previous_pres_election(dates: pd.Series) -> pd.Series:
    """Year of the most recent presidential election held strictly before each date."""
    d = pd.to_datetime(dates).to_numpy()
    idx = np.searchsorted(PRES_ELECTION_DAYS.to_numpy(), d, side="left") - 1
    yrs = pd.Series(PRES_ELECTION_DAYS.year.to_numpy()[np.clip(idx, 0, None)], index=dates.index)
    return yrs.where((idx >= 0) & pd.notna(d)).astype("Int64")


def days_to_next_election(dates: pd.Series) -> pd.Series:
    d = pd.to_datetime(dates).to_numpy()
    idx = np.searchsorted(ELECTION_DAYS.to_numpy(), d, side="left")
    nxt = ELECTION_DAYS.to_numpy()[np.clip(idx, 0, len(ELECTION_DAYS) - 1)]
    return pd.Series((nxt - d) / np.timedelta64(1, "D"), index=dates.index)


def congress_on(dates: pd.Series) -> pd.Series:
    """Congress in session on a date (each starts 3 January of odd years)."""
    d = pd.to_datetime(dates)
    y = d.dt.year - ((d.dt.month == 1) & (d.dt.day < 3)).astype(int)
    return ((y - 1787) // 2).astype("Int64")


def build() -> pd.DataFrame:
    d = pd.read_parquet(dm.OUT)
    req_date = d.request_date.fillna(d.decision_date)

    pres = president_on(d.decision_date)
    d["president"], d["pres_party"] = pres.president, pres.party
    d["admin"] = d.president.map(ADMIN_SHORT)
    d["admin_changed"] = (president_on(req_date).president.ne(d.president) & d.request_date.notna()
                          & d.president.notna())

    d["prev_election"] = previous_pres_election(req_date)
    m = pd.read_parquet(el.INTERIM / "pres_margins.parquet")[["state", "year", "margin_dr", "winner"]]
    d = d.merge(m.rename(columns={"year": "prev_election", "margin_dr": "prev_margin_dr", "winner": "prev_winner"}),
                on=["state", "prev_election"], how="left")
    d["abs_margin"] = d.prev_margin_dr.abs()
    for c in SWING_CUTOFFS:
        d[f"swing{c}"] = (d.abs_margin < c).astype("boolean").where(d.abs_margin.notna())
    d["swing"] = d.swing5
    d["state_won_by_pres_party"] = ((d.prev_winner == d.pres_party).astype("boolean")
                                    .where(d.prev_winner.notna() & d.pres_party.notna()))

    gov = pd.read_parquet(el.INTERIM / "governors.parquet")
    d["gov_party"] = el.governor_party_on(gov, d.state, req_date).to_numpy()
    d["gov_copartisan"] = (d.gov_party == d.pres_party).astype("boolean").where(d.gov_party.notna() & d.pres_party.notna())

    yr = d.decision_date.dt.year
    d["pres_election_year"] = yr % 4 == 0
    d["midterm_year"] = yr % 4 == 2
    d["days_to_next_election"] = days_to_next_election(d.decision_date)

    d["congress"] = congress_on(req_date)
    sd = pd.read_parquet(el.INTERIM / "senate_delegation.parquet")
    d = d.merge(sd[["state", "congress", "sen_d", "sen_r", "sen_i"]], on=["state", "congress"], how="left")
    dem_caucus = d.sen_d + d.sen_i
    d["sen_copartisan"] = np.where(d.pres_party == "D", dem_caucus, d.sen_r)
    d["sen_copartisan"] = d.sen_copartisan.where(d.sen_d.notna() & d.pres_party.notna())
    sc = pd.read_parquet(el.INTERIM / "senate_committees.parquet").drop(columns="source")
    d = d.merge(sc, on=["state", "congress"], how="left")
    for c in ["sen_on_approps", "sen_on_hsgac", "sen_on_epw"]:
        d[c] = d[c].astype("boolean")
    d["sen_on_fema_committee"] = d.sen_on_approps | d.sen_on_hsgac | d.sen_on_epw

    if d.request_number.duplicated().any():
        raise ValueError("politics merge duplicated requests")
    return d


def summarize(d: pd.DataFrame) -> str:
    w = d[(d.request_year >= 1996) & (d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal]
    miss = {k: int(w[c].isna().sum()) for k, c in [("margin", "prev_margin_dr"), ("governor", "gov_party"),
                                                    ("senate", "sen_copartisan"), ("committees", "sen_on_fema_committee")]}
    lines = [f"analysis rows: {len(d):,}; DR states+DC 1996+: {len(w):,}",
             f"  missing: {miss}",
             f"  admin_changed: {w.admin_changed.sum()}"]
    for v in ["swing3", "swing5", "swing10", "gov_copartisan", "state_won_by_pres_party", "pres_election_year",
              "sen_on_fema_committee"]:
        r = w.groupby(v, dropna=True).approved.agg(["mean", "size"])
        lines.append(f"  {v:24s} share={w[v].astype(float).mean():.2f}  approval "
                     + "  ".join(f"{k}: {row['mean']:.1%} (n={int(row['size'])})" for k, row in r.iterrows()))
    return "\n".join(lines)


def main() -> None:
    d = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(OUT, index=False)
    print(summarize(d))
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
