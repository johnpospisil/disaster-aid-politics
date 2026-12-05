"""Release dataset: the request-level analysis table as CSV + parquet, with a codebook.

Writes to dataset/ (committed):
- declared_requests.csv and declared_requests.parquet: every column of data/processed/requests_analysis.parquet,
  one row per request
- codebook.csv: one row per column (name, type, non-missing count, definition)
- README.md: what the data are, coverage, the data cut, how to rebuild the analysis samples, caveats, sources,
  license and citation, followed by the codebook
- index.html: README.md as a web page, served at /data/ on the project site (see dap.site)
- LICENSE: CC BY 4.0 notice

Run with `make dataset` (python -m dap.release) after `make build`.
"""

from __future__ import annotations

from pathlib import Path

import mistune
import pandas as pd

from dap.build import politics as po
from dap.build import requests as rq

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "dataset"
NAME = "declared_requests"
VERSION = "1.0.0"
REPO = "https://github.com/johnpospisil/disaster-aid-politics"
SITE = "https://johnpospisil.github.io/disaster-aid-politics"

# (group, definition). Every column of the analysis table must appear here, in table order (tested).
CODEBOOK: dict[str, tuple[str, str]] = {
    # --- request ---
    "request_number": ("Request", "FEMA's declaration request number (`declarationRequestNumber`). The row key; unique."),
    "source": ("Request", "`declarations` (approved; from Disaster Declarations Summaries) or `denials` (turned down; from "
               "Declaration Denials)."),
    "outcome": ("Request", "`approved` or `denied`."),
    "request_type": ("Request", "`major_disaster` (DR) or `emergency` (EM). Fire Management grants are not included."),
    "state": ("Request", "Two-letter state or territory code of the requesting government (for tribal requests, the "
              "state FEMA records)."),
    "tribal": ("Request", "Request from a tribal government rather than a governor."),
    "incident_type": ("Request", "FEMA's incident type as published (29 values, e.g. Severe Storm, Hurricane, Flood)."),
    "incident_name": ("Request", "FEMA's declaration title (approvals) or incident name (denials), as published."),
    "incident_id": ("Request", "FEMA incident ID."),
    "incident_begin": ("Request", "Incident start date (for denials, the requested incident start where recorded)."),
    "incident_end": ("Request", "Incident end date; missing for some ongoing or undated incidents."),
    "request_date": ("Request", "Date of the governor's or tribe's request. Before 1980 FEMA's request dates are copies "
                     "of the decision date and should not be used for timing."),
    "decision_date": ("Request", "Declaration date (approvals) or turndown date (`requestStatusDate`, denials)."),
    "disaster_number": ("Request", "FEMA disaster number (approvals only)."),
    "prog_ih": ("Request", "Individuals and Households program: declared in any designated area (approvals) or "
                "requested (denials). The two are not directly comparable."),
    "prog_ia": ("Request", "Individual Assistance: declared in any designated area (approvals) or requested (denials)."),
    "prog_pa": ("Request", "Public Assistance: declared in any designated area (approvals) or requested (denials)."),
    "prog_hm": ("Request", "Hazard Mitigation: declared in any designated area (approvals) or requested (denials)."),
    "n_designated_areas": ("Request", "Number of designated-area rows in Disaster Declarations Summaries (approvals only)."),
    "n_counties": ("Request", "Number of those rows that are counties or county equivalents (FIPS county code other than "
                   "000); 0 for statewide-only designations (approvals only)."),
    "hazard_group": ("Request", "Incident type grouped: severe_storm, flood, tropical, winter, fire, drought, geologic, "
                     "biological, other. FEMA \"Fire\" incidents named as explosions (e.g. the 2001 terrorist attacks) "
                     "are moved to other."),
    "covid": ("Request", "Biological incident decided 2020–2023 (the COVID-19 declarations)."),
    "state_or_dc": ("Request", "One of the 50 states or DC (false for territories)."),
    "approved": ("Request", "1 if approved, 0 if denied."),
    "request_year": ("Request", "Calendar year of `request_date`."),
    "decision_year": ("Request", "Calendar year of `decision_date`."),
    "decision_fy": ("Request", "Federal fiscal year of `decision_date` (October–September; FY2026 starts 1 Oct 2025)."),
    "decision_days": ("Request", "Days from request to decision."),
    "timing_valid": ("Request", "`decision_days` is usable: requested 1980 or later, with a non-negative lag."),
    "later_approved_request": ("Request", "For a denial: the request number of a later approval for the same state and "
                               "hazard group, with an incident start within 7 days (a likely appeal or re-request). "
                               "A heuristic; FEMA does not publish appeal links."),
    "later_approved_type": ("Request", "Declaration type of that later approval."),
    "flag_bad_request_date": ("Request", "Request date missing or impossible (2 rows)."),
    "flag_negative_lag": ("Request", "Request date after the decision date (11 rows)."),
    # --- damage ---
    "noaa_window_capped": ("Damage", "The incident window used for NOAA matching was capped at 60 days."),
    "noaa_hazard_covered": ("Damage", "NOAA Storm Events records this hazard (false for earthquakes, biological and "
                            "other incidents, whose NOAA fields are then missing)."),
    "noaa_events": ("Damage", "NOAA Storm Events in the same state, of a matching event type, beginning between 3 days "
                    "before the incident start and 3 days after its end."),
    "noaa_dmg_2025": ("Damage", "NOAA-recorded property + crop damage of those events, 2025 dollars (CPI-U, by event year)."),
    "noaa_dmg_property_2025": ("Damage", "NOAA-recorded property damage only, 2025 dollars."),
    "noaa_events_with_damage": ("Damage", "Matched events with damage above $0."),
    "noaa_deaths": ("Damage", "Direct + indirect deaths in matched events."),
    "noaa_injuries": ("Damage", "Direct + indirect injuries in matched events."),
    "noaa_areas": ("Damage", "Distinct counties and forecast zones with matched events."),
    "noaa_counties": ("Damage", "Distinct counties with matched events."),
    "incident_year": ("Damage", "Calendar year of the incident start (decision year if missing)."),
    "state_pop": ("Damage", "State population (Census, 1 July) in the incident year; states and DC from 1980 only."),
    "threshold_fy": ("Damage", "Fiscal year whose FEMA statewide per-capita indicator applies: the FY of the decision "
                     "date, or of the incident start from FY2024 (FEMA's rule change)."),
    "pc_threshold": ("Damage", "FEMA statewide per-capita impact indicator for that FY, nominal dollars per resident "
                     "(from the Federal Register; FY1986 on)."),
    "pc_threshold_2025": ("Damage", "The same indicator in 2025 dollars (CPI-U of the calendar year before the FY)."),
    "noaa_dmg_pc_2025": ("Damage", "`noaa_dmg_2025` ÷ `state_pop`."),
    "noaa_ratio_to_threshold": ("Damage", "`noaa_dmg_pc_2025` ÷ `pc_threshold_2025`. A public proxy for FEMA's damage test, "
                                "not FEMA's own assessment."),
    "pa_fed_2025": ("Aid", "Federal share obligated across Public Assistance projects, 2025 dollars (by declaration "
                    "year). Approved declarations with PA project data only (declared 1998 on); projects first "
                    "obligated by 1 Dec 2026."),
    "pa_projects": ("Aid", "Number of PA projects."),
    "pa_fed_pc_2025": ("Aid", "`pa_fed_2025` ÷ `state_pop`."),
    "pa_ratio_to_threshold": ("Aid", "`pa_fed_pc_2025` ÷ `pc_threshold_2025`. Exists only because a request was approved; "
                              "do not use it as a control in approval models."),
    "noaa_full_coverage": ("Damage", "Incident in 1996 or later, when NOAA began recording all event types (before 1996 "
                           "only hail, wind and tornadoes)."),
    "flag_noaa_zero_or_missing": ("Damage", "NOAA covers the hazard but recorded $0 or nothing."),
    "flag_noaa_below_pa": ("Damage", "Federal PA alone exceeds NOAA's total damage, so NOAA clearly under-records the event "
                           "(e.g. Sandy in New York, the January 2025 Los Angeles fires)."),
    # --- politics ---
    "president": ("Politics", "President in office on the decision date (inauguration day goes to the incoming president). "
                  "Missing for decisions before 20 January 1977."),
    "pres_party": ("Politics", "`D` or `R`, the president's party."),
    "admin": ("Politics", "Short administration label: Carter, Reagan, Bush 41, Clinton, Bush 43, Obama, Trump I, Biden, "
              "Trump II."),
    "admin_changed": ("Politics", "Requested under one president and decided under the next."),
    "prev_election": ("Politics", "Year of the most recent presidential election before the request date."),
    "prev_margin_dr": ("Politics", "State's presidential margin in that election, (Democratic − Republican) ÷ total votes, "
                       "in percentage points (MEDSL; 1976 on)."),
    "prev_winner": ("Politics", "Party that carried the state in that election."),
    "abs_margin": ("Politics", "Absolute value of `prev_margin_dr`."),
    "swing3": ("Politics", "`abs_margin` under 3 points."),
    "swing5": ("Politics", "`abs_margin` under 5 points."),
    "swing10": ("Politics", "`abs_margin` under 10 points."),
    "swing": ("Politics", "The default swing definition, equal to `swing5`."),
    "state_won_by_pres_party": ("Politics", "The state voted for the president's party in that election."),
    "gov_party": ("Politics", "Governor's party on the request date (DC: the mayor's). States and DC, 1980 on."),
    "gov_copartisan": ("Politics", "Governor in the president's party; independent governors count as not co-partisan."),
    "pres_election_year": ("Politics", "Decision made in a presidential election year."),
    "midterm_year": ("Politics", "Decision made in a midterm election year."),
    "days_to_next_election": ("Politics", "Days from the decision to the next federal general election."),
    "congress": ("Politics", "Congress in session on the request date (each begins 3 January of an odd year)."),
    "sen_d": ("Politics", "State's Democratic senators in that Congress (Voteview; 96th Congress, 1979, on)."),
    "sen_r": ("Politics", "State's Republican senators."),
    "sen_i": ("Politics", "State's independent senators."),
    "sen_copartisan": ("Politics", "State's senators in the president's party; independents count as Democrats (all since "
                       "1979 caucused with them). Missing for DC and territories."),
    "sen_on_approps": ("Politics", "A senator from the state sat on Appropriations in that Congress (103rd Congress, 1993, "
                       "on)."),
    "sen_on_epw": ("Politics", "A senator from the state sat on Environment and Public Works."),
    "sen_on_hsgac": ("Politics", "A senator from the state sat on Homeland Security and Governmental Affairs."),
    "sen_on_fema_committee": ("Politics", "Any of the three committees above."),
}

SAMPLES = [
    ("Approval models (1996–2026)", "`request_type == 'major_disaster' & state_or_dc & ~tribal & request_year >= 1996` "
     "(2,052 requests; the pooled logit keeps 1,924: NOAA-covered hazards with complete covariates, less 2 states "
     "and 1 hazard group in which every request had the same outcome; see `dap.models.approval`)"),
    ("Headline approval rate since 1980", "`request_type == 'major_disaster' & state_or_dc & ~tribal & request_year >= 1980`"),
    ("Aid amounts (PPML, 1999–2026)", "`request_type == 'major_disaster' & state_or_dc & ~tribal & approved == 1 & "
     "pa_fed_2025.notna() & noaa_hazard_covered & request_year >= 1999` (1,392 declarations)"),
    ("Decision timing", "`timing_valid`"),
]


def export_table() -> pd.DataFrame:
    """The analysis table, tidied for release: whole-number floats as integers, other floats rounded to 6 decimals."""
    d = pd.read_parquet(po.OUT)
    for c in d.select_dtypes("float").columns:
        s = d[c]
        if (s.dropna() % 1 == 0).all():
            d[c] = s.astype("Int64")
        else:
            d[c] = s.round(6)
    for c in d.select_dtypes("datetime").columns:
        d[c] = d[c].dt.normalize()
    return d


def codebook(d: pd.DataFrame) -> pd.DataFrame:
    def kind(s: pd.Series) -> str:
        if pd.api.types.is_bool_dtype(s):
            return "boolean"
        if pd.api.types.is_datetime64_any_dtype(s):
            return "date"
        if pd.api.types.is_integer_dtype(s):
            return "integer"
        if pd.api.types.is_float_dtype(s):
            return "number"
        return "string"

    rows = [{"column": c, "group": CODEBOOK[c][0], "type": kind(d[c]), "non_missing": int(d[c].notna().sum()),
             "definition": CODEBOOK[c][1]} for c in d.columns]
    return pd.DataFrame(rows)


def readme(d: pd.DataFrame, cb: pd.DataFrame) -> str:
    n, den = len(d), int((d.outcome == "denied").sum())
    first, last = d.decision_date.min(), d.decision_date.max()
    cut = pd.Timestamp(rq.RELEASE_FREEZE)
    lines = [
        "# Declared: request-level dataset of federal disaster declaration requests, 1953–2026",
        "",
        f"Version {VERSION}. One row per governor's or tribal government's request for a Major Disaster or Emergency "
        f"declaration: **{n:,} requests, {n - den:,} approved and {den:,} turned down**, decided "
        f"{first:%-d %B %Y} to {last:%-d %B %Y}. Each request is linked to NOAA-recorded damage, state population, "
        "FEMA's statewide per-capita indicator, Federal Public Assistance dollars and the political context on the "
        "request and decision dates. It is the analysis table behind the report "
        f"*Declared: Damage, Politics and Federal Disaster Declarations, 1980–2026* ([report]({SITE}/report/), "
        f"[code]({REPO})).",
        "",
        "| File | Contents |",
        "|---|---|",
        f"| `{NAME}.csv` | The table, UTF-8 CSV; dates as YYYY-MM-DD, booleans as True/False, missing as empty |",
        f"| `{NAME}.parquet` | The same table with column types kept |",
        "| `codebook.csv` | One row per column: group, type, non-missing count, definition |",
        "",
        "## Coverage and data cut",
        "",
        f"- **Decisions made on or before {cut:%-d %B %Y}**, the cut of the OpenFEMA download this release was "
        "built from. FEMA does not publish requests still pending, so they are absent, and recent approval rates and "
        "waits may change as those are decided.",
        "- Request dates are usable from 1980; before that FEMA's request date is a copy of the decision date.",
        "- NOAA damage covers all hazards from 1996 (before 1996: hail, wind and tornadoes only). Public Assistance "
        "dollars exist for declarations from 1998. Governor party and state population cover the 50 states and DC "
        "from 1980; Senate committee seats from 1993.",
        "- All dollars are 2025 dollars (CPI-U).",
        "",
        "## Analysis samples",
        "",
        "| Sample | Filter |",
        "|---|---|",
        *[f"| {a} | {b} |" for a, b in SAMPLES],
        "",
        "## Read before use",
        "",
        "- **NOAA damage is a public proxy, not FEMA's damage assessment.** FEMA's preliminary damage assessments are "
        "not public. NOAA's Storm Events mostly leave out public-infrastructure, debris and emergency-response costs, "
        "and under-record some catastrophes almost entirely (Sandy in New York; $0 for the January 2025 Los Angeles "
        "fires). `flag_noaa_zero_or_missing` and `flag_noaa_below_pa` mark the clearest cases.",
        "- **Program flags differ by outcome:** for approvals they record what was declared, for denials what was "
        "requested.",
        "- **Public Assistance exists only for approved requests**, so it describes aid given a declaration and must not "
        "be used to explain approval.",
        "- **Same-event links are heuristic.** `later_approved_request` pairs a denial with a later approval for the "
        "same state, hazard group and incident start within 7 days; FEMA does not publish appeal links.",
        "- **Associations only.** The political variables describe circumstances on the request and decision dates. "
        "Nothing in these data shows why a request was approved or denied.",
        "",
        "## Sources",
        "",
        "Built by `make all` from public sources; source URLs, retrieval dates and matching rules are in "
        f"[DATA.md]({REPO}/blob/main/DATA.md).",
        "",
        "- FEMA OpenFEMA: Disaster Declarations Summaries (v2), Declaration Denials (v1), Public Assistance Funded "
        "Projects Details (v2). This dataset uses data from FEMA's OpenFEMA, but is not endorsed by FEMA. FEMA cannot "
        "vouch for analyses derived from these data.",
        "- NOAA National Centers for Environmental Information, Storm Events Database.",
        "- FEMA per-capita impact indicators, Federal Register notices (each cited in `data/reference/pc_thresholds.csv`).",
        "- U.S. Census Bureau Population Estimates; U.S. Bureau of Labor Statistics CPI-U.",
        "- MIT Election Data and Science Lab, U.S. President 1976–2024, doi:10.7910/DVN/42MVDX (CC0).",
        "- Grossmann, Jordan and McCrain, Correlates of State Policy Project, IPPSR, Michigan State University "
        "(governor party 1980–2011); Wikidata (2012–2026, CC0).",
        "- Lewis, Poole, Rosenthal, Boche, Rudkin and Sonnet, Voteview (Senate members).",
        "- Stewart and Woon, Congressional Committee Assignments Data; the @unitedstates congress-legislators project (CC0).",
        "",
        "## License and citation",
        "",
        "The dataset is released under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) "
        "(see `LICENSE`). The underlying federal data are public domain; please also cite the sources above, "
        "several of which ask for it. Cite the dataset with the repository's `CITATION.cff` "
        "(GitHub's \"Cite this repository\").",
        "",
        "## Codebook",
        "",
    ]
    for g in ["Request", "Damage", "Aid", "Politics"]:
        lines += [f"### {g}", "", "| Column | Type | Non-missing | Definition |", "|---|---|---:|---|"]
        lines += [f"| `{r.column}` | {r.type} | {r.non_missing:,} | {r.definition} |"
                  for r in cb[cb.group == g].itertuples()]
        lines.append("")
    return "\n".join(lines)


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Data: federal disaster declaration requests, 1953–2026</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,600&display=swap">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#10191e);--ink:light-dark(#121212,#eef2f4);--ink2:light-dark(#5e6367,#9ba6ad);--rule:light-dark(#d9dee1,#2b3940);--link:light-dark(#1a66bd,#6fb0f5)}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Inter,system-ui,sans-serif}}
main{{max-width:980px;margin:0 auto;padding:32px max(5vw,18px) 64px}}
h1,h2,h3{{font-family:"Source Serif 4",Georgia,serif;font-weight:600;line-height:1.15;letter-spacing:-.01em}}
h1{{font-size:clamp(26px,3.6vw,38px)}}
a{{color:var(--link)}}
.dl{{display:flex;flex-wrap:wrap;gap:10px;margin:20px 0}}
.dl a{{border:1px solid var(--rule);border-radius:6px;padding:8px 14px;text-decoration:none;font-weight:500}}
table{{border-collapse:collapse;width:100%;font-size:14px;margin:8px 0 20px}}
th,td{{text-align:left;vertical-align:top;padding:6px 8px;border-bottom:1px solid var(--rule)}}
th{{color:var(--ink2);font-weight:500;border-bottom-color:var(--ink)}}
code{{font-size:.9em}}
</style>
</head>
<body><main>
<p><a href="../">← Declared: project home</a></p>
<div class="dl"><a href="{name}.csv" download>CSV ({csv_mb:.1f} MB)</a><a href="{name}.parquet" download>Parquet ({pq_mb:.1f} MB)</a><a href="codebook.csv" download>Codebook (CSV)</a><a href="LICENSE">License</a></div>
{body}
</main></body>
</html>
"""

LICENSE = """Creative Commons Attribution 4.0 International (CC BY 4.0)

The files in this folder (declared_requests.csv, declared_requests.parquet, codebook.csv, README.md) are licensed
under the Creative Commons Attribution 4.0 International License. You may share and adapt them for any purpose,
provided you give appropriate credit, link to the license and indicate if changes were made.

Full legal code: https://creativecommons.org/licenses/by/4.0/legalcode

The underlying U.S. federal data (FEMA, NOAA, Census, BLS, Federal Register) are in the public domain. MEDSL,
Wikidata and @unitedstates data are CC0. Correlates of State Policy, Voteview and Stewart and Woon ask to be cited;
see README.md.
"""


def main() -> None:
    d = export_table()
    missing, extra = set(d.columns) - set(CODEBOOK), set(CODEBOOK) - set(d.columns)
    if missing or extra:
        raise ValueError(f"codebook out of date: undocumented {sorted(missing)}, stale {sorted(extra)}")
    cb = codebook(d)
    OUT.mkdir(exist_ok=True)
    d.to_csv(OUT / f"{NAME}.csv", index=False, date_format="%Y-%m-%d")
    d.to_parquet(OUT / f"{NAME}.parquet", index=False)
    cb.to_csv(OUT / "codebook.csv", index=False)
    md = readme(d, cb)
    (OUT / "README.md").write_text(md)
    html = mistune.create_markdown(plugins=["table"])(md)
    mb = {k: (OUT / f"{NAME}.{k}").stat().st_size / 1e6 for k in ["csv", "parquet"]}
    (OUT / "index.html").write_text(PAGE.format(name=NAME, csv_mb=mb["csv"], pq_mb=mb["parquet"], body=html))
    (OUT / "LICENSE").write_text(LICENSE)
    print(f"{len(d):,} rows × {d.shape[1]} columns -> {OUT}")


if __name__ == "__main__":
    main()
