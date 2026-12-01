# DATA.md: sources and provenance

For each dataset, record the source URL, the retrieval date, coverage, row counts, the license, and any known gaps.
OpenFEMA and NOAA data are U.S. federal government works (public domain).

| Dataset | Source | Retrieved | Coverage | Rows | Notes |
|---|---|---|---|---|---|
| OpenFEMA Disaster Declarations Summaries (v2) | `https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries` | 2026-12-01 | 1953–2026 | 70,620 (declaration × area); 5,289 unique disasters (2,950 DR, 661 EM, 1,678 FM) | Refreshed 2026-11-18 |
| OpenFEMA Declaration Denials (v1) | `https://www.fema.gov/api/open/v1/DeclarationDenials` | 2026-12-01 | 1953–2026-07 | 1,303 (881 Major Disaster, 422 Emergency) | All `Turndown`; 26 tribal; 58 states/territories |
| OpenFEMA PA Funded Projects Details (v2) | `https://www.fema.gov/api/open/v2/PublicAssistanceFundedProjectsDetails` | 2026-12-01 | sample: declared 2024 | 25,637 projects (852,151 total) | 92 disasters; $11.15 bn federal share obligated (nominal) |
| OpenFEMA Housing Assistance Owners (v2), IA | `https://www.fema.gov/api/open/v2/HousingAssistanceOwners` | 2026-12-01 | sample: 2024 DRs | 16,130 (disaster × zip) | 56 disasters; $4.22 bn IHP approved. Renters: `HousingAssistanceRenters` v2 |
| NOAA Storm Events details | `https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/` | 2026-12-01 | 1950–2026, one file per year | 2024: 69,802 events, 51 columns | See NOAA notes below |
| FEMA per-capita indicators | Federal Register API, FEMA notices | 2026-12-01 (search only) | 2011–2026 found | — | Built in P03 |
| CPI-U | _P03_ | | | | |
| Census population | _P08_ | | | | |
| Elections / governors / Senate | _P10_ | | | | |

## P02 access-check findings (2026-12-01)

The probe scripts are in [scripts/access_check/](scripts/access_check/). Sample pulls are saved in `data/raw/p02_sample/`, which git ignores.

### OpenFEMA: other datasets that may be useful
- `FemaWebDisasterDeclarations` v1 (5,294 rows): one row per declaration, so it may be simpler for P05 than collapsing the Summaries.
- `PublicAssistanceFundedProjectsSummaries` v1, `PublicAssistanceApplicants` v1.
- `IndividualsAndHouseholdsProgramValidRegistrations` v2 (26.3 M rows; only for the county-level IA stretch goal).

### Declaration Denials
- Fields: `declarationRequestNumber`, `stateAbbreviation`, `tribalRequest`, `declarationRequestDate`, `declarationRequestType` (Major Disaster / Emergency), `incidentName`, `requestedIncidentTypes`, `requestedIncidentBeginDate`/`EndDate`, `currentRequestStatus`, `requestStatusDate`, and program-requested flags (IH/IA/PA/HM), `incidentId`.
- The only nulls are in `requestedIncidentEndDate` (7.6%).
- One bad date: request 99067 (KS) has `declarationRequestDate` = 0999-08-05. It will be fixed or dropped in P05.
- Major Disaster denials run at about 5–20 per year from 1980 on (21 in 2025, 10 so far in 2026).
- **Before 1980, request dates are just copies of the decision date:** the median time from request to decision is 0 days in the 1950s–70s, then 17 days in the 1980s, 29 in the 1990s, 41 in the 2000s and 2010s, and 66 in the 2020s. Analyses of timing therefore start in 1980.

### Disaster Declarations Summaries
- `declarationRequestNumber` and `declarationRequestDate` are filled in on every row, so time from request to decision can be calculated for approvals too.
- Median time from request to declaration (major disasters): 0 days before 1980, 5 days in the 1980s and 1990s, 8 in the 2000s, 12 in the 2010s, 20 in 2020–26. Six records have negative lags; they will be flagged in P05.
- **No request number appears in both Denials and Summaries,** so the two datasets can be stacked into one request panel without double counting.
- Major-disaster declarations per year (unique disaster numbers): 2020 = 104 (COVID), 2024 = 100, 2025 = 45, 2026 = 60.

### NOAA Storm Events
- NOAA publishes several revisions of some years (for example 2026 has `c20261026` and `c20261119`). The downloader must keep **only the newest revision for each year.**
- `DAMAGE_PROPERTY` and `DAMAGE_CROPS` are text with K/M/B suffixes ("1.50K", "0.00K", "2.10B"). In 2024 about 22% are blank. A blank means not estimated, which is different from zero.
- `CZ_TYPE`: C = county and Z = NWS forecast zone (43% of 2024 events). Matching zones to counties needs the NWS zone–county correlation file.
- **Before 1996 NOAA records only three event types: hail, thunderstorm wind and tornado.** The 1985 and 1995 files have only these three types; 1996 has 34. So before 1996 there is no NOAA damage for floods, hurricanes, winter storms, fires and so on, which are most declarations.
  - **Implication:** the main damage-controlled models should use 1996–2026. For 1980–95, use other damage measures, such as FEMA PA obligations for approved requests, or run a smaller tornado and severe-storm analysis. This affects P09 and P19, and how the spec's question about administrations since 1980 can be answered.
- Damage is blank much more often in 1996 (76%) than in 2024 (22%), so the quality of damage reporting improves over time.

### FEMA per-capita indicator thresholds
- The Federal Register API (FEMA agency, search "per capita indicator") found the statewide indicator notices for 2011–2020, 2023, 2024 and 2026, and the countywide notices for 2011–2026.
- **Gaps to fill in P03:** the statewide notices for FY2021, FY2022 and FY2025, and every year before 2011. Before 2011 the indicator was $1 per capita from 1986 to 1998 and then adjusted each year for inflation (44 CFR 206.48); the pre-API notices need to be found in the Federal Register archive on govinfo.

## Matching rules

_To be written in P05 (request panel) and P09 (damage linkage)._
