# Declared: request-level dataset of federal disaster declaration requests, 1953–2026

Version 1.0.0. One row per governor's or tribal government's request for a Major Disaster or Emergency declaration: **4,914 requests, 3,611 approved and 1,303 turned down**, decided 2 May 1953 to 26 November 2026. Each request is linked to NOAA-recorded damage, state population, FEMA's statewide per-capita indicator, Federal Public Assistance dollars and the political context on the request and decision dates. It is the analysis table behind the report *Declared: Damage, Politics and Federal Disaster Declarations, 1980–2026* ([report](https://johnpospisil.github.io/disaster-aid-politics/report/), [code](https://github.com/johnpospisil/disaster-aid-politics)).

| File | Contents |
|---|---|
| `declared_requests.csv` | The table, UTF-8 CSV; dates as YYYY-MM-DD, booleans as True/False, missing as empty |
| `declared_requests.parquet` | The same table with column types kept |
| `codebook.csv` | One row per column: group, type, non-missing count, definition |

## Coverage and data cut

- **Decisions made on or before 26 November 2026**, the cut of the OpenFEMA download this release was built from. FEMA does not publish requests still pending, so they are absent, and recent approval rates and waits may change as those are decided.
- Request dates are usable from 1980; before that FEMA's request date is a copy of the decision date.
- NOAA damage covers all hazards from 1996 (before 1996: hail, wind and tornadoes only). Public Assistance dollars exist for declarations from 1998. Governor party and state population cover the 50 states and DC from 1980; Senate committee seats from 1993.
- All dollars are 2025 dollars (CPI-U).

## Analysis samples

| Sample | Filter |
|---|---|
| Approval models (1996–2026) | `request_type == 'major_disaster' & state_or_dc & ~tribal & request_year >= 1996` (2,052 requests; the pooled logit keeps 1,924: NOAA-covered hazards with complete covariates, less 2 states and 1 hazard group in which every request had the same outcome; see `dap.models.approval`) |
| Headline approval rate since 1980 | `request_type == 'major_disaster' & state_or_dc & ~tribal & request_year >= 1980` |
| Aid amounts (PPML, 1999–2026) | `request_type == 'major_disaster' & state_or_dc & ~tribal & approved == 1 & pa_fed_2025.notna() & noaa_hazard_covered & request_year >= 1999` (1,392 declarations) |
| Decision timing | `timing_valid` |

## Read before use

- **NOAA damage is a public proxy, not FEMA's damage assessment.** FEMA's preliminary damage assessments are not public. NOAA's Storm Events mostly leave out public-infrastructure, debris and emergency-response costs, and under-record some catastrophes almost entirely (Sandy in New York; $0 for the January 2025 Los Angeles fires). `flag_noaa_zero_or_missing` and `flag_noaa_below_pa` mark the clearest cases.
- **Program flags differ by outcome:** for approvals they record what was declared, for denials what was requested.
- **Public Assistance exists only for approved requests**, so it describes aid given a declaration and must not be used to explain approval.
- **Same-event links are heuristic.** `later_approved_request` pairs a denial with a later approval for the same state, hazard group and incident start within 7 days; FEMA does not publish appeal links.
- **Associations only.** The political variables describe circumstances on the request and decision dates. Nothing in these data shows why a request was approved or denied.

## Sources

Built by `make all` from public sources; source URLs, retrieval dates and matching rules are in [DATA.md](https://github.com/johnpospisil/disaster-aid-politics/blob/main/DATA.md).

- FEMA OpenFEMA: Disaster Declarations Summaries (v2), Declaration Denials (v1), Public Assistance Funded Projects Details (v2). This dataset uses data from FEMA's OpenFEMA, but is not endorsed by FEMA. FEMA cannot vouch for analyses derived from these data.
- NOAA National Centers for Environmental Information, Storm Events Database.
- FEMA per-capita impact indicators, Federal Register notices (each cited in `data/reference/pc_thresholds.csv`).
- U.S. Census Bureau Population Estimates; U.S. Bureau of Labor Statistics CPI-U.
- MIT Election Data and Science Lab, U.S. President 1976–2024, doi:10.7910/DVN/42MVDX (CC0).
- Grossmann, Jordan and McCrain, Correlates of State Policy Project, IPPSR, Michigan State University (governor party 1980–2011); Wikidata (2012–2026, CC0).
- Lewis, Poole, Rosenthal, Boche, Rudkin and Sonnet, Voteview (Senate members).
- Stewart and Woon, Congressional Committee Assignments Data; the @unitedstates congress-legislators project (CC0).

## License and citation

The dataset is released under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/) (see `LICENSE`). The underlying federal data are public domain; please also cite the sources above, several of which ask for it. Cite the dataset with the repository's `CITATION.cff` (GitHub's "Cite this repository").

## Codebook

### Request

| Column | Type | Non-missing | Definition |
|---|---|---:|---|
| `request_number` | integer | 4,914 | FEMA's declaration request number (`declarationRequestNumber`). The row key; unique. |
| `source` | string | 4,914 | `declarations` (approved; from Disaster Declarations Summaries) or `denials` (turned down; from Declaration Denials). |
| `outcome` | string | 4,914 | `approved` or `denied`. |
| `request_type` | string | 4,914 | `major_disaster` (DR) or `emergency` (EM). Fire Management grants are not included. |
| `state` | string | 4,914 | Two-letter state or territory code of the requesting government (for tribal requests, the state FEMA records). |
| `tribal` | boolean | 4,914 | Request from a tribal government rather than a governor. |
| `incident_type` | string | 4,914 | FEMA's incident type as published (29 values, e.g. Severe Storm, Hurricane, Flood). |
| `incident_name` | string | 4,914 | FEMA's declaration title (approvals) or incident name (denials), as published. |
| `incident_id` | integer | 4,914 | FEMA incident ID. |
| `incident_begin` | date | 4,914 | Incident start date (for denials, the requested incident start where recorded). |
| `incident_end` | date | 4,806 | Incident end date; missing for some ongoing or undated incidents. |
| `request_date` | date | 4,912 | Date of the governor's or tribe's request. Before 1980 FEMA's request dates are copies of the decision date and should not be used for timing. |
| `decision_date` | date | 4,914 | Declaration date (approvals) or turndown date (`requestStatusDate`, denials). |
| `disaster_number` | integer | 3,611 | FEMA disaster number (approvals only). |
| `prog_ih` | boolean | 4,914 | Individuals and Households program: declared in any designated area (approvals) or requested (denials). The two are not directly comparable. |
| `prog_ia` | boolean | 4,914 | Individual Assistance: declared in any designated area (approvals) or requested (denials). |
| `prog_pa` | boolean | 4,914 | Public Assistance: declared in any designated area (approvals) or requested (denials). |
| `prog_hm` | boolean | 4,914 | Hazard Mitigation: declared in any designated area (approvals) or requested (denials). |
| `n_designated_areas` | integer | 3,611 | Number of designated-area rows in Disaster Declarations Summaries (approvals only). |
| `n_counties` | integer | 3,611 | Number of those rows that are counties or county equivalents (FIPS county code other than 000); 0 for statewide-only designations (approvals only). |
| `hazard_group` | string | 4,914 | Incident type grouped: severe_storm, flood, tropical, winter, fire, drought, geologic, biological, other. FEMA "Fire" incidents named as explosions (e.g. the 2001 terrorist attacks) are moved to other. |
| `covid` | boolean | 4,914 | Biological incident decided 2020–2023 (the COVID-19 declarations). |
| `state_or_dc` | boolean | 4,914 | One of the 50 states or DC (false for territories). |
| `approved` | integer | 4,914 | 1 if approved, 0 if denied. |
| `request_year` | integer | 4,912 | Calendar year of `request_date`. |
| `decision_year` | integer | 4,914 | Calendar year of `decision_date`. |
| `decision_fy` | integer | 4,914 | Federal fiscal year of `decision_date` (October–September; FY2026 starts 1 Oct 2025). |
| `decision_days` | integer | 4,912 | Days from request to decision. |
| `timing_valid` | boolean | 4,914 | `decision_days` is usable: requested 1980 or later, with a non-negative lag. |
| `later_approved_request` | integer | 34 | For a denial: the request number of a later approval for the same state and hazard group, with an incident start within 7 days (a likely appeal or re-request). A heuristic; FEMA does not publish appeal links. |
| `later_approved_type` | string | 34 | Declaration type of that later approval. |
| `flag_bad_request_date` | boolean | 4,914 | Request date missing or impossible (2 rows). |
| `flag_negative_lag` | boolean | 4,914 | Request date after the decision date (11 rows). |

### Damage

| Column | Type | Non-missing | Definition |
|---|---|---:|---|
| `noaa_window_capped` | boolean | 4,914 | The incident window used for NOAA matching was capped at 60 days. |
| `noaa_hazard_covered` | boolean | 4,914 | NOAA Storm Events records this hazard (false for earthquakes, biological and other incidents, whose NOAA fields are then missing). |
| `noaa_events` | integer | 4,463 | NOAA Storm Events in the same state, of a matching event type, beginning between 3 days before the incident start and 3 days after its end. |
| `noaa_dmg_2025` | number | 4,463 | NOAA-recorded property + crop damage of those events, 2025 dollars (CPI-U, by event year). |
| `noaa_dmg_property_2025` | number | 4,390 | NOAA-recorded property damage only, 2025 dollars. |
| `noaa_events_with_damage` | integer | 4,463 | Matched events with damage above $0. |
| `noaa_deaths` | integer | 4,463 | Direct + indirect deaths in matched events. |
| `noaa_injuries` | integer | 4,463 | Direct + indirect injuries in matched events. |
| `noaa_areas` | integer | 4,463 | Distinct counties and forecast zones with matched events. |
| `noaa_counties` | integer | 4,463 | Distinct counties with matched events. |
| `incident_year` | integer | 4,914 | Calendar year of the incident start (decision year if missing). |
| `state_pop` | integer | 3,400 | State population (Census, 1 July) in the incident year; states and DC from 1980 only. |
| `threshold_fy` | integer | 4,914 | Fiscal year whose FEMA statewide per-capita indicator applies: the FY of the decision date, or of the incident start from FY2024 (FEMA's rule change). |
| `pc_threshold` | number | 3,330 | FEMA statewide per-capita impact indicator for that FY, nominal dollars per resident (from the Federal Register; FY1986 on). |
| `pc_threshold_2025` | number | 3,330 | The same indicator in 2025 dollars (CPI-U of the calendar year before the FY). |
| `noaa_dmg_pc_2025` | number | 3,107 | `noaa_dmg_2025` ÷ `state_pop`. |
| `noaa_ratio_to_threshold` | number | 2,878 | `noaa_dmg_pc_2025` ÷ `pc_threshold_2025`. A public proxy for FEMA's damage test, not FEMA's own assessment. |
| `noaa_full_coverage` | boolean | 4,914 | Incident in 1996 or later, when NOAA began recording all event types (before 1996 only hail, wind and tornadoes). |
| `flag_noaa_zero_or_missing` | boolean | 4,914 | NOAA covers the hazard but recorded $0 or nothing. |
| `flag_noaa_below_pa` | boolean | 4,914 | Federal PA alone exceeds NOAA's total damage, so NOAA clearly under-records the event (e.g. Sandy in New York, the January 2025 Los Angeles fires). |

### Aid

| Column | Type | Non-missing | Definition |
|---|---|---:|---|
| `pa_fed_2025` | number | 1,811 | Federal share obligated across Public Assistance projects, 2025 dollars (by declaration year). Approved declarations with PA project data only (declared 1998 on); projects first obligated by 1 Dec 2026. |
| `pa_projects` | integer | 1,811 | Number of PA projects. |
| `pa_fed_pc_2025` | number | 1,741 | `pa_fed_2025` ÷ `state_pop`. |
| `pa_ratio_to_threshold` | number | 1,741 | `pa_fed_pc_2025` ÷ `pc_threshold_2025`. Exists only because a request was approved; do not use it as a control in approval models. |

### Politics

| Column | Type | Non-missing | Definition |
|---|---|---:|---|
| `president` | string | 3,982 | President in office on the decision date (inauguration day goes to the incoming president). Missing for decisions before 20 January 1977. |
| `pres_party` | string | 3,982 | `D` or `R`, the president's party. |
| `admin` | string | 3,982 | Short administration label: Carter, Reagan, Bush 41, Clinton, Bush 43, Obama, Trump I, Biden, Trump II. |
| `admin_changed` | boolean | 4,914 | Requested under one president and decided under the next. |
| `prev_election` | integer | 3,993 | Year of the most recent presidential election before the request date. |
| `prev_margin_dr` | number | 3,804 | State's presidential margin in that election, (Democratic − Republican) ÷ total votes, in percentage points (MEDSL; 1976 on). |
| `prev_winner` | string | 3,804 | Party that carried the state in that election. |
| `abs_margin` | number | 3,804 | Absolute value of `prev_margin_dr`. |
| `swing3` | boolean | 3,804 | `abs_margin` under 3 points. |
| `swing5` | boolean | 3,804 | `abs_margin` under 5 points. |
| `swing10` | boolean | 3,804 | `abs_margin` under 10 points. |
| `swing` | boolean | 3,804 | The default swing definition, equal to `swing5`. |
| `state_won_by_pres_party` | boolean | 3,793 | The state voted for the president's party in that election. |
| `gov_party` | string | 3,400 | Governor's party on the request date (DC: the mayor's). States and DC, 1980 on. |
| `gov_copartisan` | boolean | 3,400 | Governor in the president's party; independent governors count as not co-partisan. |
| `pres_election_year` | boolean | 4,914 | Decision made in a presidential election year. |
| `midterm_year` | boolean | 4,914 | Decision made in a midterm election year. |
| `days_to_next_election` | integer | 4,914 | Days from the decision to the next federal general election. |
| `congress` | integer | 4,914 | Congress in session on the request date (each begins 3 January of an odd year). |
| `sen_d` | integer | 3,442 | State's Democratic senators in that Congress (Voteview; 96th Congress, 1979, on). |
| `sen_r` | integer | 3,442 | State's Republican senators. |
| `sen_i` | integer | 3,442 | State's independent senators. |
| `sen_copartisan` | integer | 3,442 | State's senators in the president's party; independents count as Democrats (all since 1979 caucused with them). Missing for DC and territories. |
| `sen_on_approps` | boolean | 2,862 | A senator from the state sat on Appropriations in that Congress (103rd Congress, 1993, on). |
| `sen_on_epw` | boolean | 2,862 | A senator from the state sat on Environment and Public Works. |
| `sen_on_hsgac` | boolean | 2,862 | A senator from the state sat on Homeland Security and Governmental Affairs. |
| `sen_on_fema_committee` | boolean | 2,862 | Any of the three committees above. |
