"""Link each request to damage and severity measures.

For each request (data/interim/requests.parquet) this adds:
- NOAA Storm Events in the same state whose begin date falls within the incident window
  [incident_begin - BUFFER, incident_end + BUFFER] (incident_end missing -> begin + DEFAULT_LEN days;
  windows capped at MAX_WINDOW days), restricted to NOAA event types that fit the request's hazard group.
  Sums: damage (2025 $), deaths, injuries, event counts, distinct counties/zones hit.
- State population for the incident year, damage per capita, and the ratio of damage per capita to
  FEMA's statewide per-capita impact indicator (both in 2025 $).
- FEMA Public Assistance federal obligations (2025 $) for approved requests with PA project data
  (declared 1998 onward).
- Flags for requests whose hazard NOAA does not cover, and for NOAA damage that is $0 or missing.

NOAA damage counts all property and crop damage (private included), whereas FEMA's indicator applies
to eligible public-assistance damage. The ratio is a proxy for severity relative to the threshold,
not FEMA's own test. See DATA.md.

Output: data/interim/requests_damage.parquet. Run with `python -m dap.build.damage`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from dap.build import requests as rq
from dap.ingest import noaa_storms as ns
from dap.ingest import population as pp
from dap.ingest import thresholds as th
from dap.ingest.openfema import load as load_fema

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data" / "interim" / "requests_damage.parquet"

BUFFER_DAYS = 3        # NOAA begin dates often differ from FEMA incident dates by a day or two
DEFAULT_LEN_DAYS = 7   # when FEMA gives no incident end date
MAX_WINDOW_DAYS = 60   # cap for long incidents (droughts, multi-month floods); flagged
NOAA_FULL_COVERAGE_YEAR = 1996

CONVECTIVE = {"Thunderstorm Wind", "Hail", "Tornado", "Lightning", "Heavy Rain", "High Wind",
              "Strong Wind", "Funnel Cloud"}
FLOOD = {"Flood", "Flash Flood", "Heavy Rain", "Debris Flow", "Coastal Flood", "Lakeshore Flood",
         "Storm Surge/Tide", "High Surf", "Seiche"}
TROPICAL = {"Hurricane (Typhoon)", "Hurricane", "Tropical Storm", "Tropical Depression",
            "Storm Surge/Tide"}
WINTER = {"Winter Storm", "Blizzard", "Heavy Snow", "Ice Storm", "Winter Weather", "Lake-Effect Snow",
          "Sleet", "Frost/Freeze", "Cold/Wind Chill", "Extreme Cold/Wind Chill", "Freezing Fog",
          "High Wind", "Strong Wind", "Avalanche"}
NOAA_TYPES = {
    "severe_storm": CONVECTIVE | FLOOD,
    "flood": FLOOD | CONVECTIVE,
    "tropical": TROPICAL | FLOOD | CONVECTIVE,
    "winter": WINTER | {"Flood", "Coastal Flood"},
    "fire": {"Wildfire", "Dense Smoke", "High Wind", "Strong Wind"},
    "drought": {"Drought", "Heat", "Excessive Heat"},
    "geologic": {"Tsunami", "Debris Flow", "Volcanic Ash", "Volcanic Ashfall", "Avalanche"},
    # biological, other: NOAA does not record these hazards
}
NOT_COVERED_TYPES = {"Earthquake"}  # in the geologic group, but NOAA Storm Events has no earthquakes

STATE_NAMES = {
    "ALABAMA": "AL", "ALASKA": "AK", "ARIZONA": "AZ", "ARKANSAS": "AR", "CALIFORNIA": "CA",
    "COLORADO": "CO", "CONNECTICUT": "CT", "DELAWARE": "DE", "DISTRICT OF COLUMBIA": "DC",
    "FLORIDA": "FL", "GEORGIA": "GA", "HAWAII": "HI", "IDAHO": "ID", "ILLINOIS": "IL", "IL": "IL",
    "INDIANA": "IN", "IOWA": "IA", "KANSAS": "KS", "KENTUCKY": "KY", "LOUISIANA": "LA", "MAINE": "ME",
    "MARYLAND": "MD", "MASSACHUSETTS": "MA", "MICHIGAN": "MI", "MINNESOTA": "MN", "MISSISSIPPI": "MS",
    "MISSOURI": "MO", "MONTANA": "MT", "NEBRASKA": "NE", "NEVADA": "NV", "NEW HAMPSHIRE": "NH",
    "NEW JERSEY": "NJ", "NEW MEXICO": "NM", "NEW YORK": "NY", "NORTH CAROLINA": "NC",
    "NORTH DAKOTA": "ND", "OHIO": "OH", "OKLAHOMA": "OK", "OREGON": "OR", "PENNSYLVANIA": "PA",
    "RHODE ISLAND": "RI", "SOUTH CAROLINA": "SC", "SOUTH DAKOTA": "SD", "TENNESSEE": "TN",
    "TEXAS": "TX", "UTAH": "UT", "VERMONT": "VT", "VIRGINIA": "VA", "WASHINGTON": "WA",
    "WEST VIRGINIA": "WV", "WISCONSIN": "WI", "WYOMING": "WY", "PUERTO RICO": "PR", "GUAM": "GU",
    "VIRGIN ISLANDS": "VI", "AMERICAN SAMOA": "AS",
}


MATCH_COLS = ["request_number", "noaa_window_capped", "noaa_hazard_covered", "noaa_events", "noaa_dmg_2025",
              "noaa_dmg_property_2025", "noaa_events_with_damage", "noaa_deaths", "noaa_injuries",
              "noaa_areas", "noaa_counties"]


def _days(n: int) -> pd.Timedelta:
    return pd.to_timedelta(n, unit="D")


def incident_window(begin: pd.Series, end: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Start/end of the NOAA matching window and a flag for windows capped at MAX_WINDOW_DAYS."""
    begin, end = pd.to_datetime(begin).astype("datetime64[ns]"), pd.to_datetime(end).astype("datetime64[ns]")
    end = end.fillna(begin + _days(DEFAULT_LEN_DAYS))
    end = end.where(end >= begin, begin)
    capped = (end - begin).dt.days > MAX_WINDOW_DAYS
    end = end.where(~capped, begin + _days(MAX_WINDOW_DAYS))
    return begin - _days(BUFFER_DAYS), end + _days(BUFFER_DAYS), capped


def load_noaa() -> pd.DataFrame:
    cols = ["state", "begin_date", "event_type", "cz_type", "cz_fips", "state_fips",
            f"dmg_total_{th.BASE_YEAR}", f"dmg_property_{th.BASE_YEAR}", "dmg_property", "deaths", "injuries"]
    n = pd.read_parquet(ns.OUT, columns=cols)
    n["st"] = n.state.map(STATE_NAMES)
    n = n.dropna(subset=["st", "begin_date"]).sort_values(["st", "begin_date"]).reset_index(drop=True)
    n["area"] = n.cz_type + n.state_fips.astype("string") + "-" + n.cz_fips.astype("string")
    return n


def match_noaa(req: pd.DataFrame, noaa: pd.DataFrame) -> pd.DataFrame:
    """One row per request with summed NOAA measures (NaN where NOAA cannot speak to the request)."""
    lo, hi, capped = incident_window(req.incident_begin, req.incident_end)
    dmg, dmgp = f"dmg_total_{th.BASE_YEAR}", f"dmg_property_{th.BASE_YEAR}"
    by_state = {st: g for st, g in noaa.groupby("st", sort=False)}
    out = []
    for i, r in enumerate(req.itertuples(index=False)):
        rec = {"request_number": r.request_number, "noaa_window_capped": bool(capped.iloc[i])}
        types = None if r.incident_type in NOT_COVERED_TYPES else NOAA_TYPES.get(r.hazard_group)
        g = by_state.get(r.state)
        rec["noaa_hazard_covered"] = types is not None
        if types is None or g is None or pd.isna(r.incident_begin):
            out.append(rec)
            continue
        dates = g.begin_date.to_numpy()
        a, b = np.searchsorted(dates, lo.iloc[i].to_datetime64(), "left"), \
            np.searchsorted(dates, hi.iloc[i].to_datetime64(), "right")
        e = g.iloc[a:b]
        e = e[e.event_type.isin(types)]
        rec.update({
            "noaa_events": len(e),
            "noaa_dmg_2025": e[dmg].sum(min_count=1) if len(e) else 0.0,
            "noaa_dmg_property_2025": e[dmgp].sum(min_count=1) if len(e) else 0.0,
            "noaa_events_with_damage": int((e.dmg_property > 0).sum()),
            "noaa_deaths": float(e.deaths.sum()),
            "noaa_injuries": float(e.injuries.sum()),
            "noaa_areas": e.area.nunique(),
            "noaa_counties": int(e.loc[e.cz_type == "C", "area"].nunique()),
        })
        out.append(rec)
    m = pd.DataFrame(out).reindex(columns=MATCH_COLS)
    # events matched but every damage field blank -> 0 (nothing recorded), not unknown
    m["noaa_dmg_2025"] = m.noaa_dmg_2025.where(m.noaa_dmg_2025.notna() | ~(m.noaa_events > 0), 0.0)
    return m


def pa_obligations() -> pd.DataFrame:
    """Federal PA obligations per disaster, in 2025 $ (deflated by declaration year)."""
    pa = load_fema("PublicAssistanceFundedProjectsDetails")[["disasterNumber", "declarationDate",
                                                             "federalShareObligated", "firstObligationDate"]]
    cut = rq.pa_freeze_date()          # data freeze: projects first obligated after the cut are left out
    if cut is not None:
        first = pd.to_datetime(pa.firstObligationDate, utc=True).dt.tz_localize(None)
        pa = pa[first.isna() | (first <= cut + pd.Timedelta(days=1) - pd.Timedelta(seconds=1))]
    year = pd.to_datetime(pa.declarationDate, utc=True).dt.year
    pa = pa.assign(pa_fed_2025=th.to_real(pa.federalShareObligated.fillna(0).to_numpy(), year.to_numpy()))
    g = pa.groupby("disasterNumber").agg(pa_fed_2025=("pa_fed_2025", "sum"), pa_projects=("pa_fed_2025", "size"))
    return g.reset_index().rename(columns={"disasterNumber": "disaster_number"})


def build() -> pd.DataFrame:
    req = pd.read_parquet(rq.OUT)
    m = match_noaa(req, load_noaa())
    d = req.merge(m, on="request_number", how="left", validate="1:1")

    # population of the state in the incident year (states + DC only)
    pop = pd.read_parquet(pp.OUT_STATE)[["state", "year", "pop"]].rename(columns={"pop": "state_pop"})
    d["incident_year"] = d.incident_begin.dt.year.fillna(d.decision_year).astype("Int64")
    d = d.merge(pop, left_on=["state", "incident_year"], right_on=["state", "year"], how="left").drop(columns="year")

    # FEMA's statewide indicator in force (by incident start from FY2024, by decision date before)
    fy_dec = d.decision_fy
    ref_date = d.decision_date.where(fy_dec < 2024, d.incident_begin.fillna(d.decision_date))
    d["threshold_fy"] = th.fiscal_year(ref_date).astype("Int64").to_numpy()
    d["pc_threshold"] = th.threshold_for(ref_date, "statewide").to_numpy()
    cpi = th.load_cpi()
    d["pc_threshold_2025"] = d.pc_threshold * d.threshold_fy.sub(1).map(cpi[th.BASE_YEAR] / cpi).astype(float)

    d["noaa_dmg_pc_2025"] = d.noaa_dmg_2025 / d.state_pop
    d["noaa_ratio_to_threshold"] = d.noaa_dmg_pc_2025 / d.pc_threshold_2025

    pa = pa_obligations()
    d = d.merge(pa, on="disaster_number", how="left")
    d["pa_fed_pc_2025"] = d.pa_fed_2025 / d.state_pop
    d["pa_ratio_to_threshold"] = d.pa_fed_pc_2025 / d.pc_threshold_2025

    d["noaa_full_coverage"] = d.incident_year >= NOAA_FULL_COVERAGE_YEAR
    d["flag_noaa_zero_or_missing"] = d.noaa_hazard_covered & ~(d.noaa_dmg_2025 > 0)
    # FEMA's federal PA share alone (~75% of eligible public damage) exceeds NOAA's total damage estimate:
    # NOAA clearly undercounts. Only observable for approved requests with PA data; NOT usable as a
    # control in approval models (PA exists only because the request was approved).
    d["flag_noaa_below_pa"] = d.noaa_hazard_covered & (d.pa_fed_2025 > d.noaa_dmg_2025.fillna(0))
    if d.request_number.duplicated().any():
        raise ValueError("damage merge duplicated requests")
    return d


def summarize(d: pd.DataFrame) -> str:
    w = d[(d.request_year >= 1996) & (d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal]
    cov = w[w.noaa_hazard_covered]
    med = cov.groupby("approved").noaa_ratio_to_threshold.median()
    below = cov.loc[cov.pa_fed_2025.notna(), "flag_noaa_below_pa"].mean()
    return "\n".join([
        f"requests: {len(d):,}; DR states+DC 1996+: {len(w):,}",
        f"  NOAA hazard covered: {len(cov):,} ({len(cov) / len(w):.0%}); not covered: {len(w) - len(cov)}",
        f"  covered with NOAA damage > 0: {(cov.noaa_dmg_2025 > 0).mean():.0%}",
        f"  covered with 0 events matched: {(cov.noaa_events == 0).mean():.0%}",
        f"  median NOAA damage/capita / threshold: approved {med[1]:.2f}, denied {med[0]:.2f}",
        f"  window capped (> {MAX_WINDOW_DAYS} days): {w.noaa_window_capped.sum()}",
        f"  approved with PA data: {w.loc[w.approved == 1, 'pa_fed_2025'].notna().mean():.0%}",
        f"  approved+PA where PA federal > NOAA damage: {below:.0%}",
    ])


def main() -> None:
    d = build()
    d.to_parquet(OUT, index=False)
    print(summarize(d))
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
