"""Data export for the state explorer (P23): app/data.json, read by app/index.html.

One record per request (states, DC and territories; tribal requests excluded), 1980–2026.
Damage ratios are shown only where NOAA covers the hazard fully (1996 on, plus earlier
hail/wind/tornado events), matching the analysis window. Dollars are 2025 $ (CPI-U).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from dap.build import politics as po

APP = Path(__file__).resolve().parents[3] / "app"
OUT = APP / "data.json"
FIRST_YEAR = 1980

ADMINS = ["Carter", "Reagan", "Bush 41", "Clinton", "Bush 43", "Obama", "Trump I", "Biden", "Trump II"]
INAUGURATIONS = {"Carter": "1977-01-20", "Reagan": "1981-01-20", "Bush 41": "1989-01-20",
                 "Clinton": "1993-01-20", "Bush 43": "2001-01-20", "Obama": "2009-01-20",
                 "Trump I": "2017-01-20", "Biden": "2021-01-20", "Trump II": "2025-01-20"}
TERRITORIES = {"PR", "VI", "GU", "AS", "MP", "FM", "MH", "PW"}
FIELDS = ["state", "req", "dec", "ok", "type", "hazard", "name", "days", "ratio", "pa",
          "admin", "gov_co", "swing", "covid", "later_ok"]


SMALL = {"And", "Of", "The", "In", "On", "At", "For", "To", "With", "From", "By", "Or", "A"}


def _title(name: str) -> str:
    """FEMA names are upper case: title-case them, keeping short joining words lower case."""
    words = name.strip().title().split(" ")
    return " ".join(w.lower() if i and w in SMALL else w for i, w in enumerate(words))


def _date(s: pd.Series) -> list:
    return [None if pd.isna(x) else x.strftime("%Y-%m-%d") for x in s]


def _num(s: pd.Series, digits: int) -> list:
    return [None if pd.isna(x) else round(float(x), digits) for x in s]


def _flag(s: pd.Series) -> list:
    return [None if pd.isna(x) else int(bool(x)) for x in s]


def sample(d: pd.DataFrame | None = None) -> pd.DataFrame:
    d = pd.read_parquet(po.OUT) if d is None else d
    year = d.request_date.dt.year.fillna(d.decision_date.dt.year)
    return d[(~d.tribal) & (year >= FIRST_YEAR)].sort_values(["state", "decision_date"]).reset_index(drop=True)


def records(w: pd.DataFrame) -> dict:
    ratio = w.noaa_ratio_to_threshold.where(w.noaa_full_coverage.fillna(False).astype(bool))
    days = w.decision_days.astype("Float64").where(w.timing_valid)
    cols = {
        "state": w.state.tolist(),
        "req": _date(w.request_date),
        "dec": _date(w.decision_date),
        "ok": w.approved.astype(int).tolist(),
        "type": np.where(w.request_type == "major_disaster", "DR", "EM").tolist(),
        "hazard": w.incident_type.fillna("Other").tolist(),
        "name": [_title(x) for x in w.incident_name.fillna("")],
        "days": _num(days, 0),
        "ratio": _num(ratio, 3),
        "pa": _num(w.pa_fed_2025, -3),
        "admin": w.admin.tolist(),
        "gov_co": _flag(w.gov_copartisan),
        "swing": _flag(w.swing),
        "covid": w.covid.astype(int).tolist(),
        "later_ok": w.later_approved_request.notna().astype(int).tolist(),
    }
    return {"fields": FIELDS, "rows": [list(r) for r in zip(*(cols[f] for f in FIELDS))]}


def build() -> dict:
    w = sample()
    states = sorted(w.state.unique(), key=lambda s: (s in TERRITORIES, s))
    out = {
        "meta": {
            "first_year": FIRST_YEAR,
            "data_cut": w.decision_date.max().strftime("%Y-%m-%d"),
            "admins": [{"name": a, "start": INAUGURATIONS[a]} for a in ADMINS],
            "territories": sorted(TERRITORIES & set(states)),
            "n": len(w),
            "source": "OpenFEMA Declarations Summaries and Declaration Denials; NOAA Storm Events; "
                      "FEMA PA Funded Projects; Census population; FEMA per-capita indicator (Federal Register). "
                      "Dollars in 2025 $ (CPI-U).",
        },
        "states": states,
        **records(w),
    }
    return out


def main() -> Path:
    APP.mkdir(exist_ok=True)
    data = build()
    OUT.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False))
    print(f"wrote {OUT} ({OUT.stat().st_size / 1e3:.0f} KB, {data['meta']['n']} requests, {len(data['states'])} states)")
    return OUT


if __name__ == "__main__":
    main()
