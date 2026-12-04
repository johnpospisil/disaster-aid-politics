"""Build the request panel: one row per governor/tribal request for a declaration.

Approvals come from Disaster Declarations Summaries (collapsed from declaration × area to one
row per disaster number). Denials (turndowns) come from Declaration Denials. Only Major Disaster
(DR) and Emergency (EM) requests are kept; Fire Management (FM) grants follow a separate
process and have no denial records. The matching rules are in DATA.md.

Data freeze: only decisions made on or before FREEZE are kept, so a rebuild from a fresh download reproduces this
release even after OpenFEMA publishes newer decisions. Set the environment variable DAP_FREEZE to another date
(YYYY-MM-DD) to move the cut, or to `latest` to keep everything; the pinned tests then need re-pinning.

Output: data/interim/requests.parquet. Run with `python -m dap.build.requests`.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from dap.ingest.openfema import load

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "data" / "interim" / "requests.parquet"

TYPE_FROM_CODE = {"DR": "major_disaster", "EM": "emergency"}
TYPE_FROM_LABEL = {"Major Disaster": "major_disaster", "Emergency": "emergency"}

HAZARD_GROUP = {
    "Severe Storm": "severe_storm", "Tornado": "severe_storm", "Straight-Line Winds": "severe_storm",
    "Coastal Storm": "severe_storm",
    "Flood": "flood", "Dam/Levee Break": "flood", "Mud/Landslide": "flood",
    "Hurricane": "tropical", "Typhoon": "tropical", "Tropical Storm": "tropical",
    "Tropical Depression": "tropical",
    "Snowstorm": "winter", "Winter Storm": "winter", "Severe Ice Storm": "winter", "Freezing": "winter",
    "Fire": "fire",
    "Drought": "drought",
    "Earthquake": "geologic", "Volcanic Eruption": "geologic", "Tsunami": "geologic",
    "Biological": "biological",
}

STATES_DC = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA",
    "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM",
    "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA",
    "WV", "WI", "WY",
}

TIMING_START_YEAR = 1980   # request dates before this are copies of the decision date (DATA.md)
DENIAL_RELIABLE_START = 1980   # first year denial outcomes are used in analyses (P06, DATA.md)
PROGRAM_FLAGS_START = 1993     # denials record requested programs from here on (>=80% populated)
RELEASE_FREEZE = "2026-11-26"   # last decision date in the release snapshot (OpenFEMA, retrieved 2026-12-01)
RELEASE_PA_FREEZE = "2026-12-01"   # PA projects first obligated by this date (the release download's last)
APPEAL_WINDOW_DAYS = 7     # incident start dates this close = same event (a wider window linked separate storms)


def _date(s: pd.Series) -> pd.Series:
    """Parse to tz-naive dates; impossible dates (e.g. year 0999) become NaT."""
    d = pd.to_datetime(s, errors="coerce", utc=True).dt.tz_localize(None).dt.normalize()
    return d.where(d.dt.year >= 1950)


def approvals(dds: pd.DataFrame) -> pd.DataFrame:
    d = dds[dds.declarationType.isin(TYPE_FROM_CODE)]
    areas = d.groupby("disasterNumber").agg(
        n_designated_areas=("designatedArea", "size"),
        n_counties=("fipsCountyCode", lambda s: int((s.astype(str) != "000").sum())),
        # programs are declared per designated area: a program counts if declared for any area (P26 fix;
        # before, the first area row's flags were used)
        **{f"any_{c}": (c, lambda s: bool(s.astype(bool).any())) for c in
           ["ihProgramDeclared", "iaProgramDeclared", "paProgramDeclared", "hmProgramDeclared"]})
    one = d.sort_values("disasterNumber").drop_duplicates("disasterNumber").set_index("disasterNumber")
    one = one.join(areas).reset_index()
    return pd.DataFrame({
        "request_number": one.declarationRequestNumber.astype("int64"),
        "source": "declarations",
        "outcome": "approved",
        "request_type": one.declarationType.map(TYPE_FROM_CODE),
        "state": one.state,
        "tribal": one.tribalRequest.astype(bool),
        "incident_type": one.incidentType,
        "incident_name": one.declarationTitle,
        "incident_id": one.incidentId.astype("int64"),
        "incident_begin": _date(one.incidentBeginDate),
        "incident_end": _date(one.incidentEndDate),
        "request_date": _date(one.declarationRequestDate),
        "decision_date": _date(one.declarationDate),
        "disaster_number": one.disasterNumber.astype("Int64"),
        "prog_ih": one.any_ihProgramDeclared.astype(bool),
        "prog_ia": one.any_iaProgramDeclared.astype(bool),
        "prog_pa": one.any_paProgramDeclared.astype(bool),
        "prog_hm": one.any_hmProgramDeclared.astype(bool),
        "n_designated_areas": one.n_designated_areas.astype("Int64"),
        "n_counties": one.n_counties.astype("Int64"),
    })


def denials(den: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "request_number": den.declarationRequestNumber.astype("int64"),
        "source": "denials",
        "outcome": "denied",
        "request_type": den.declarationRequestType.map(TYPE_FROM_LABEL),
        "state": den.stateAbbreviation,
        "tribal": den.tribalRequest.astype(bool),
        "incident_type": den.requestedIncidentTypes,
        "incident_name": den.incidentName,
        "incident_id": den.incidentId.astype("int64"),
        "incident_begin": _date(den.requestedIncidentBeginDate).fillna(_date(den.incidentBeginDate)),
        "incident_end": _date(den.requestedIncidentEndDate),
        "request_date": _date(den.declarationRequestDate),
        "decision_date": _date(den.requestStatusDate),
        "disaster_number": pd.array([pd.NA] * len(den), dtype="Int64"),
        # For denials these flags record what was requested; for approvals, what was declared.
        "prog_ih": den.ihProgramRequested.astype(bool),
        "prog_ia": den.iaProgramRequested.astype(bool),
        "prog_pa": den.paProgramRequested.astype(bool),
        "prog_hm": den.hmProgramRequested.astype(bool),
        "n_designated_areas": pd.array([pd.NA] * len(den), dtype="Int64"),
        "n_counties": pd.array([pd.NA] * len(den), dtype="Int64"),
    })


def flag_possible_appeals(p: pd.DataFrame, window: int = APPEAL_WINDOW_DAYS) -> pd.DataFrame:
    """Link each denial to a later approval of the same event: same state and hazard group,
    incident start within `window` days, decided on or after the denial. This catches successful
    appeals and requests that were denied as one type but approved as the other (e.g. EM denied,
    DR approved). FEMA does not publish these links, so this is a heuristic flag."""
    den = p.loc[p.outcome == "denied", ["request_number", "state", "hazard_group", "incident_begin",
                                       "decision_date"]]
    app = p.loc[p.outcome == "approved", ["request_number", "state", "hazard_group", "incident_begin",
                                         "decision_date", "request_type"]]
    m = den.merge(app, on=["state", "hazard_group"], suffixes=("", "_app"))
    gap = (m.incident_begin_app - m.incident_begin).dt.days.abs()
    m = m[(gap <= window) & (m.decision_date_app >= m.decision_date)]
    m = m.assign(gap=gap).sort_values(["request_number", "gap"]).drop_duplicates("request_number")
    link = m.set_index("request_number")
    p = p.copy()
    p["later_approved_request"] = p.request_number.map(link.request_number_app).astype("Int64")
    p["later_approved_type"] = p.request_number.map(link.request_type)
    return p


def freeze_date() -> pd.Timestamp | None:
    v = os.environ.get("DAP_FREEZE", RELEASE_FREEZE).strip()
    return None if v.lower() == "latest" else pd.Timestamp(v)


def pa_freeze_date() -> pd.Timestamp | None:
    """Cut for PA projects (by first obligation date): the release download's own cut by default, else DAP_FREEZE."""
    v = os.environ.get("DAP_FREEZE", "").strip()
    if not v:
        return pd.Timestamp(RELEASE_PA_FREEZE)
    return None if v.lower() == "latest" else pd.Timestamp(v)


def build(freeze: pd.Timestamp | None = None) -> pd.DataFrame:
    p = pd.concat([approvals(load("DisasterDeclarationsSummaries")),
                   denials(load("DeclarationDenials"))], ignore_index=True)
    freeze = freeze_date() if freeze is None else freeze
    if freeze is not None:
        p = p[p.decision_date <= freeze].copy()
    if p.request_number.duplicated().any():
        raise ValueError("request_number appears in both approvals and denials")

    p["hazard_group"] = p.incident_type.map(HAZARD_GROUP).fillna("other")
    # FEMA codes some man-made events as "Fire" (the 2001 terrorist attacks, plant and pipeline explosions);
    # they are not natural hazards and NOAA does not record them.
    manmade_fire = (p.incident_type == "Fire") & p.incident_name.str.contains("EXPLOSION", case=False, na=False)
    p.loc[manmade_fire, "hazard_group"] = "other"
    p["covid"] = (p.incident_type == "Biological") & p.decision_date.dt.year.between(2020, 2023)
    p["state_or_dc"] = p.state.isin(STATES_DC)
    p["approved"] = (p.outcome == "approved").astype(int)

    p["request_year"] = p.request_date.dt.year.astype("Int64")
    p["decision_year"] = p.decision_date.dt.year.astype("Int64")
    p["decision_fy"] = (p.decision_date.dt.year + (p.decision_date.dt.month >= 10)).astype("Int64")
    p["decision_days"] = (p.decision_date - p.request_date).dt.days.astype("Int64")
    p["timing_valid"] = (
        (p.request_year >= TIMING_START_YEAR) & (p.decision_days >= 0)).fillna(False).astype(bool)

    p = flag_possible_appeals(p)
    p["flag_bad_request_date"] = p.request_date.isna()
    p["flag_negative_lag"] = (p.decision_days < 0).fillna(False).astype(bool)
    return p.sort_values(["request_date", "request_number"], na_position="last").reset_index(drop=True)


def summarize(p: pd.DataFrame) -> str:
    n_app, n_den = (p.outcome == "approved").sum(), (p.outcome == "denied").sum()
    lines = [f"requests: {len(p):,} ({n_app:,} approved, {n_den:,} denied)"]
    lines.append(p.groupby(["request_type", "outcome"]).size().unstack().to_string())
    a = p[(p.request_year >= 1980) & (p.request_type == "major_disaster") & p.state_or_dc & ~p.tribal]
    lines.append(f"major-disaster approval rate, states+DC, 1980+: {a.approved.mean():.1%} (n={len(a):,})")
    lines.append(f"timing_valid: {p.timing_valid.sum():,}; negative lags: {p.flag_negative_lag.sum()}; "
                 f"bad request dates: {p.flag_bad_request_date.sum()}")
    lines.append(f"denials with a possible later approval: {p.later_approved_request.notna().sum()}")
    return "\n".join(lines)


def main() -> None:
    p = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    p.to_parquet(OUT, index=False)
    print(summarize(p))
    print(f"data freeze: decisions to {freeze_date().date() if freeze_date() is not None else 'latest'}")
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
