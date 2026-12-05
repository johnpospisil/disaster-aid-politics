# DATA.md: sources and provenance

For each dataset, record the source URL, the retrieval date, coverage, row counts, the license, and any known gaps.
OpenFEMA and NOAA data are U.S. federal government works (public domain). Licenses and terms for every source are listed under [Licenses and terms of use](#licenses-and-terms-of-use) below the table.

**Rebuilding.** Every dataset below except the hand-curated reference tables is downloaded by a script and cached in `data/raw/` (git-ignored). `make all` re-downloads anything missing and rebuilds `data/interim/`, `data/processed/`, the tables, the figures, the report, the state explorer data and the validation check. The retrieval dates below are those of the build this release was made from. **Data freeze:** the request panel keeps only decisions made on or before 26 November 2026 (`RELEASE_FREEZE` in `src/dap/build/requests.py`), and Public Assistance keeps only projects first obligated on or before 1 December 2026 (`RELEASE_PA_FREEZE`, the release download's own cut), so a rebuild from a later download reproduces the release. A fresh rebuild on 2026-12-04 found 20 newer requests (decided 1–2 December 2026), which the freeze excludes, no change to any existing request, and Public Assistance obligations revised by a net −$0.8 million across 56 declarations (out of $162 billion). To update the analysis, set `DAP_FREEZE=latest` (or a later date) and re-pin the tests.

| Dataset | Source | Retrieved | Coverage | Rows | Notes |
|---|---|---|---|---|---|
| OpenFEMA Disaster Declarations Summaries (v2) | `https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries.parquet` | 2026-12-01 | declared 1953-05-02 → 2026-11-26 | 70,620 (declaration × area); 5,289 unique disasters (2,950 DR, 661 EM, 1,678 FM) | Refreshed 2026-11-18 |
| OpenFEMA FEMA Web Disaster Declarations (v1) | `https://www.fema.gov/api/open/v1/FemaWebDisasterDeclarations.parquet` | 2026-12-01 | 1953 → 2026-11-26 | 5,294 (one per declaration) | Refreshed 2026-11-18 |
| OpenFEMA Declaration Denials (v1) | `https://www.fema.gov/api/open/v1/DeclarationDenials.parquet` | 2026-12-01 | requested 1953 → 2026-07-21; decided → 2026-10-07 | 1,303 (881 Major Disaster, 422 Emergency) | All `Turndown`; 26 tribal; 58 states/territories |
| OpenFEMA PA Funded Projects Details (v2) | `https://www.fema.gov/api/open/v2/PublicAssistanceFundedProjectsDetails.parquet` | 2026-12-01 | declared 1998-08-26 → 2026-10-27 | 852,151 projects; 1,811 disasters | $286.0 bn federal share obligated (nominal); 92 MB |
| OpenFEMA Housing Assistance Owners (v2), IA | `https://www.fema.gov/api/open/v2/HousingAssistanceOwners.parquet` | 2026-12-01 | declared 2002 → 2026 | 161,236 (disaster × zip); 639 disasters | Refreshed 2026-12-01 |
| OpenFEMA Housing Assistance Renters (v2), IA | `https://www.fema.gov/api/open/v2/HousingAssistanceRenters.parquet` | 2026-12-01 | declared 2002 → 2026 | 148,750 (disaster × zip); 638 disasters | Refreshed 2026-12-01 |
| NOAA Storm Events details | `https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/` (newest revision per year) → `data/interim/noaa_events.parquet` | 2026-12-02 | events beginning 1980–2026 | 2,001,966 events (357 MB raw .gz; 50 MB parquet) | `data/raw/noaa/manifest.json` lists each file and its row count |
| FEMA per-capita impact indicators | Federal Register (notices + 1999 rule), built by `scripts/build_pc_thresholds.py` → [data/reference/pc_thresholds.csv](data/reference/pc_thresholds.csv) | 2026-12-01 | statewide FY1986–FY2027; countywide FY2002–FY2027 | 68 | Every row cites its FR notice (citation, doc number, URL) |
| CPI-U (annual average) | BLS CUUR0000SA0 via FRED `CPIAUCNS` → [data/reference/cpi_u.csv](data/reference/cpi_u.csv) | 2026-12-01 | 1970–2026 | 57 | 2025 = 11 months (Oct 2025 not published); 2026 = Jan–Oct |
| Census population (county & state, July 1) | Census PEP: e8089co.txt (1980s), 99c8_00.txt (1990s), co-est00int-tot.csv (2000s), cc-est2020int-agesex-SS.csv (2010s), co-est2025-alldata.csv (V2025) → `data/interim/population_{county,state}.parquet` | 2026-12-02 | 1980–2025 (+2026 carried forward) | 147,688 county-years (3,141–3,144 counties/yr); 2,397 state-years | State = sum of counties; matches Census state rows exactly |
| Presidential results by state | MEDSL U.S. President 1976–2024 (Harvard Dataverse doi:10.7910/DVN/42MVDX, v10.1, file 1976-2024-president.csv) → `data/interim/pres_margins.parquet` | 2026-12-02 | 1976–2024 | 663 (51 × 13) | CC0 |
| Presidents | [data/reference/presidents.csv](data/reference/presidents.csv) (whitehouse.gov) | 2026-12-02 | 1977–2029 | 9 terms | hand-curated |
| Governors | CSPP v2.6 `govparty_c` (1980–2011, ippsr.msu.edu) + Wikidata P39/P102 (2012–2026) + [overrides](data/reference/governor_party_overrides.csv) → `data/interim/governors.parquet` | 2026-12-02 | 1980–2026 | 1,740 intervals | DC = mayor (D) |
| Senate delegations | Voteview HSall_members.csv → `data/interim/senate_delegation.parquet` | 2026-12-02 | 96th–119th Congress | 1,200 | |
| Senate committee seats | Stewart & Woon senate_assignments_103-115-3.xls (103rd–115th) + unitedstates/congress-legislators committee-membership-current.yaml snapshots (116th–119th) → `data/interim/senate_committees.parquet` | 2026-12-02 | 103rd–119th (1993–2026) | 850 (50 × 17) | |
| State boundaries (map) | Census cartographic boundary file `https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_20m.zip` → `data/raw/census/cb_2024_us_state_20m/` (cached by `dap.viz.maps`) | 2026-12-02 | 2024 vintage, 1:20M | 52 shapes (50 states, DC, PR) | Public domain; projected to USA Contiguous Albers (ESRI:102003), AK scaled 0.35 and moved into an inset |

## Licenses and terms of use

| Source | Terms | Attribution used here |
|---|---|---|
| OpenFEMA (Declarations Summaries, Web Declarations, Declaration Denials, PA Funded Projects, Housing Assistance) | U.S. government work, public domain. OpenFEMA's [terms and conditions](https://www.fema.gov/about/openfema/terms-conditions) ask products built on its data not to imply FEMA endorsement (exact wording to be checked there; the page refused automated access on 2026-12-03). | "This project uses data from FEMA's OpenFEMA, but is not endorsed by FEMA. FEMA cannot vouch for analyses derived from these data." |
| NOAA NCEI Storm Events Database | U.S. government work, public domain | NOAA National Centers for Environmental Information, Storm Events Database |
| Federal Register notices (per-capita indicators) | U.S. government work, public domain | Each row of `data/reference/pc_thresholds.csv` cites its notice |
| BLS CPI-U (via FRED) | BLS data are public domain; FRED is the retrieval route | U.S. Bureau of Labor Statistics, CPI-U, series CUUR0000SA0 (FRED `CPIAUCNS`) |
| Census population estimates and boundary files | U.S. government work, public domain | U.S. Census Bureau, Population Estimates Program; cartographic boundary files |
| MEDSL U.S. President 1976–2024 | CC0 1.0 | MIT Election Data and Science Lab, doi:10.7910/DVN/42MVDX |
| Correlates of State Policy (governor party, 1980–2011) | Free to use; IPPSR asks users to cite the dataset | Grossmann, Jordan, and McCrain, Correlates of State Policy Project, IPPSR, Michigan State University |
| Wikidata (governors, 2012–2026) | CC0 1.0 | Wikidata |
| Voteview (Senate members) | Free to use; citation requested | Lewis, Poole, Rosenthal, Boche, Rudkin and Sonnet, *Voteview: Congressional Roll-Call Votes Database* |
| Stewart and Woon committee assignments (103rd–115th) | Free academic data; citation requested | Charles Stewart III and Jonathan Woon, Congressional Committee Assignments Data |
| unitedstates/congress-legislators (116th–119th committees) | CC0 1.0 | The @unitedstates project |
| News and policy sources for 2025–26 (AP, E&E News, Rumbach, Tennessee Lookout, BPC, NLC) | Cited and linked only; no text or data redistributed | See [2025–26 reporting](#202526-reporting-p20-retrieved-2026-12-02) |

What the repository itself redistributes: the hand-curated tables in `data/reference/` (built from the public-domain and CC0 sources above, each row or file cited), the derived output tables in `reports/tables/`, `app/data.json` (derived from the analysis table) and the release dataset in `dataset/` (the full analysis table, CC BY 4.0, with the source credits above in its README). Raw downloads are not committed.

## P02 access-check findings (2026-12-01)

The probe scripts are in [scripts/access_check/](scripts/access_check/). Sample pulls are saved in `data/raw/p02_sample/`, which git ignores.

### OpenFEMA full ingest (P04, 2026-12-01)
- Run `make ingest-fema` (`src/dap/ingest/openfema.py`). Each dataset comes from FEMA's **full-file parquet export** (`…/<Dataset>.parquet`), and the download is checked against the catalog `recordCount` and for duplicate keys. Results are logged in `data/raw/openfema/manifest.json`, which records lastRefresh, the retrieval time, row counts, warnings and columns. A dataset is downloaded again only if its `lastRefresh` changes, or with `--force`.
- **Why not page through the API:** paging PA Funded Projects Details took about 18 minutes, and the API's own `$inlinecount` (852,055) didn't match the catalog `recordCount` (852,151) or the rows actually returned (852,151). The full files took 4.5 minutes for all six datasets and match the catalog exactly. Paging is still available with `--paged`.
- PA Funded Projects Details has no `id` field; its unique key is `hash`.
- **Coverage limits:** **PA project data covers disasters declared from 1998-08-26 on** (2 in 1998, 57 in 1999). **IA housing data covers declarations from 2002 on.** So FEMA aid dollars can't be a damage measure before about 1999, aid models run on 1999–2026, and IA on 2002–2026.
- All six datasets match the catalog with no duplicate keys.
- Date columns come through as text in the exports, and P05 parses them. The denial dated 0999-08-05 becomes NaT.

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
- **Before 1996 NOAA records only three event types: hail, thunderstorm wind and tornado** (confirmed for every year 1980–95 in P07). The 1985 and 1995 files have only these three types; 1996 has 34. So before 1996 there is no NOAA damage for floods, hurricanes, winter storms, fires and so on, which are most declarations.
  - **Implication:** the main damage-controlled models should use 1996–2026. For 1980–95, use other damage measures, such as FEMA PA obligations for approved requests, or run a smaller tornado and severe-storm analysis. This affects P09 and P19, and how the spec's question about administrations since 1980 can be answered.
- Damage is blank much more often in 1996 (76%) than in 2024 (22%), so the quality of damage reporting improves over time.

### NOAA Storm Events ingest (P07, 2026-12-02)
- Run `make ingest-noaa` (`src/dap/ingest/noaa_storms.py`). It downloads the newest `_cYYYYMMDD` revision of each year's details file for 1980–2026 (47 files, 357 MB), reads 29 columns (narratives dropped), and writes `data/interim/noaa_events.parquet`. That gives 2,001,966 events with unique `event_id`s.
- **Damage parsing:** `DAMAGE_PROPERTY`/`DAMAGE_CROPS` raw suffixes are K (1.21 M values), none (147k), M (20.6k), B (122) and H/h (6). They are parsed to dollars as `dmg_property` and `dmg_crops`. A bare "K" or "0K" means $0; a blank means not reported (NaN); every non-blank string parses (checked in a test). `dmg_*_2025` are in 2025 dollars using CPI-U for the year the event began. `dmg_total_2025` = property + crops, NaN only if both are blank.
- **How damage was recorded has changed over time:**
  - **1980–1995: only hail, thunderstorm wind and tornado** (3 event types). The damage field is never blank. The share of events with damage above $0 is about 6–16% in 1980–92, then jumps to 35–43% in 1993–95, likely a change in Storm Data practice before the 1996 overhaul.
  - **1996 on: 34–51 event types a year.** The damage field is blank for about 70–75% of events in 1996–2009 but only about 20% from 2010. The share with damage above $0 stays steady at about 20–29%, so blanks in 1996–2009 mostly mean nothing was entered rather than unknown damage.
  - About 35–43% of events from 1996 on are recorded by NWS forecast zone (`cz_type` = Z) rather than county. P09 needs the NWS zone–county correlation file.
- **Large events check out:** the largest single events in 2025 dollars are Katrina storm surge in Orleans Parish ($29.5 bn), the Camp Fire ($21.8 bn), Wilma in Palm Beach ($16.5 bn), and Harvey in Harris and Galveston ($13.1 bn each). The largest years are 2005 ($166 bn), 2017 ($108 bn), 2018 ($55 bn) and 2012 ($55 bn).
- **⚠️ NOAA misses some of the costliest recent disasters.** Every Wildfire and High Wind event for the **January 2025 Los Angeles fires** (Palisades and Eaton, 7 Jan 2025) is recorded as **$0.00K**. NOAA's 2025 total is only $4.9 bn, and the fourth quarter of 2024, which includes Hurricane Milton, is only $2.8 bn. NOAA damage is an estimate made by the local NWS office and can be zero or far too low for exactly the catastrophic events that get declared. This is the spec's risk "NOAA damage estimates are poor", now confirmed. **P09 and P19 must therefore** (a) flag requests where NOAA damage is $0 or missing, (b) use other severity measures: deaths and injuries, number of events and counties hit, FEMA PA obligations for approved requests from 1999, and declared county counts, and (c) run robustness checks without NOAA damage.
- One event (id 5338997, a 2003 waterspout) has no state. It is kept, and drops out of the state joins.
- Figure: `reports/figures/p07_noaa_damage_by_year.png`.

### Population (P08, 2026-12-02)
- Run `python -m dap.ingest.population` (`src/dap/ingest/population.py`). Raw files are cached in `data/raw/census/`. Coverage is the 50 states and DC; territories are not included and are flagged out by `state_or_dc` in the panel.
- **Sources by decade:** 1980–89 intercensal (`e8089co.txt`, 1980 = the April 1980 census count); 1990–99 CO-99-8 (`99c8_00.txt`, July); 2000–09 intercensal (`co-est00int-tot.csv`); 2010–19 2010–2020 intercensal (released 2024; `cc-est2020int-agesex-SS.csv`, YEAR codes 2–11 = July 2010–2019); 2020–25 Vintage 2025 (`co-est2025-alldata.csv`).
- **2026:** Vintage 2026 is not out yet (Census releases state totals from late December), so the 2025 values are copied forward and marked `carried_forward = True`. Rerun once V2026 is published.
- **Parsing problems fixed:**
  - The 1980s file is fixed-width text in 5-year blocks, and long county names wrap onto a second line. It is parsed by tokens.
  - **Two county lines in Census's 1990s file are corrupted** (NUL bytes): Sevier Co., UT (49041) and Windsor Co., VT (50027). Each is the only damaged county in its state, so it is filled exactly as state total minus the other counties (`source = census_co-99-8_residual`). The filled 1996–99 values match the digits still legible on the corrupted lines.
- **Validation:**
  - **The summed state totals match the state rows Census prints in each file for all 1,836 state-years** (1980s, 1990s, 2000s, 2020s; the 2010s files carry no state rows).
  - The US total for 1980 is 226,542,250.
  - Compared with FRED state series, differences are under 1% except in two cases. In 2010–19 DC and NY differ by up to 3–4%, because we use the 2010–2020 intercensal revision while FRED appears to carry the older postcensal vintage. VT in 1990 differed by 9.6% before the corrupted-line fix.
- **County definitions change over time:**
  - **From 2020, Connecticut's 9 planning regions (09110–09190) replace its 8 counties (09001–09015).** NOAA and FEMA may still use the old county codes, which P09 must handle (for example with a crosswalk, or by working at state level for CT).
  - Other changes: Alaska boroughs, Virginia independent cities (e.g. Bedford city merged 2013), and Broomfield CO (08014, 2001).
  - Use the county FIPS valid for each year and aggregate to state where needed. All main models work at state level.

### Political data (P10, 2026-12-02)
Run `python -m dap.ingest.elections` (`src/dap/ingest/elections.py`).
- **Presidential margins:** `margin_dr` = (D − R) ÷ total votes × 100 for each state and election year from 1976 to 2024. Each nominee's votes are summed across all ballot lines; in New York, fusion lines such as Working Families and Conservative are listed as "OTHER" in MEDSL. Checked against known results: FL 2000 −0.01 (Bush by 537 votes), PA 2020 +1.16, GA 2020 +0.24, WI 2016 −0.76, PA 2024 −1.71.
- **Governors:**
  - **1980–2011: Correlates of State Policy** (Jordan & Grossmann, MSU IPPSR, v2.6, `govparty_c`: 1 = D, 0 = R, 0.5 = independent). It gives **one value per calendar year, coded to the governor who held office for most of the year**. Mid-year changes are therefore approximate. For example, AL 1993 is coded D because Hunt (R) was removed in April and Folsom (D) took over.
  - **2012–2026: Wikidata** office-holder statements for "Governor of <State>". Each governor serves until the next one's start date, and party is taken from their dated party statements on the date in question.
  - **Wikidata is unreliable before 2012:** it lists Amy Klobuchar as a Minnesota governor and "Robert Ritchie" as Florida's governor in 1993. That is why CSPP is used before 2012.
  - **Two party switches are corrected** with cited overrides in `data/reference/governor_party_overrides.csv`: Lincoln Chafee (RI) was independent until 2013-05-30 and a Democrat after, and Jim Justice (WV) switched from Democrat to Republican on 2017-08-03.
  - **DC** has a mayor rather than a governor, and every mayor has been a Democrat since 1975.
  - Tests check that **every state has exactly one governor on every day from 1980 to 2026**, and that the national R/D/I counts match published tallies for each February 2012–2026 and for 1981, 1995, 2001, 2009 and 2011.
  - `governor_party_on(gov, state, date)` looks up the party in office for each request.
- **Senate delegations (Voteview):** the number of D, R and other senators per state per Congress (96th–119th). Anyone who served during a Congress is counted, so replacements can push a state above 2.
- **Senate committees:**
  - The flags `sen_on_approps`, `sen_on_hsgac` and `sen_on_epw` mean at least one of the state's senators served on Appropriations, (Homeland Security and) Governmental Affairs, or Environment and Public Works during that Congress. HSGAC/Governmental Affairs oversees FEMA, EPW has jurisdiction over the Stafford Act, and Appropriations funds the Disaster Relief Fund.
  - 103rd–115th Congresses come from the Stewart & Woon assignments, codes 306/344/332. Codes 321 and 380 each appear once under these committee names but otherwise belong to Commerce and Rules, so they are excluded.
  - 116th–119th come from congress-legislators snapshots as of about June of each Congress's first year (commits 2579cea0, 0d87f6bb, 75d8966f, 6ac17cb6), so mid-Congress changes are missed.
  - **Before the 103rd Congress (pre-1993) there are no committee data,** which is outside the main window anyway.
  - Each Congress has about 27–30 states on Appropriations, 13–18 on HSGAC and 17–21 on EPW, consistent across both sources.

### FEMA per-capita impact indicators (P03, 2026-12-01)
- FEMA uses the **statewide** indicator (44 CFR 206.48(a)(1)) and the **countywide** indicator (for designating areas) as damage benchmarks for Public Assistance. They are published each fall as "Notice of Adjustment of Statewide/Countywide Per Capita **Impact** Indicator". These are different from the "Statewide Per Capita Indicator for Recommending a **Cost Share** Adjustment" notices, which are excluded here.
- **FY2002–FY2027:** both indicators come from yearly FR notices (52 notices), which the builder script parses. The parsed values were checked by hand on FY2010 (decreased to $1.29 after the 2009 CPI deflation, 74 FR 51297) and FY2016 ("will remain at $1.41", 80 FR 61836).
- **FY2001:** statewide $1.04, from 65 FR 61170 ("Notice of Adjustment of Disaster Grant Amounts"). No countywide value was published, so it is left blank rather than backed out of the CPI change.
- **FY1986–FY2000:** statewide $1.00. The 1999 final rule (64 FR 47697) describes "$1.00 per capita as an indicator for Public Assistance … in use without change for the past fifteen years" in 1985 dollars, and starts inflation indexing from then on. FY1986 is therefore an approximate start; before it there was no formal indicator. No countywide indicator existed before FY2002.
- **FY2026 was published late:** the notices came out on 2026-09-29, effective retroactively from 2025-10-01. The FY2027 notices followed on 2026-11-06.
- **Rule change from FY2024:** the indicator applies by **incident start date** rather than declaration date (`applies_by` column). `threshold_for()` takes whichever date fits.
- **Real value:** in 2025 dollars, the statewide indicator fell from $2.99 (FY1986) to $1.93 (FY2000), a 35% drop, and has stayed between $1.92 and $1.96 since FY2001. So a fixed nominal threshold before 2001 became easier to meet over time, which matters for comparing approval rates across the 1980s and 1990s. See `reports/figures/ref_pc_threshold_real.png`.

### CPI-U
- `to_real(amount, year)` converts to 2025 dollars using the annual-average CPI-U.
- BLS skipped October 2025 because of the lapse in appropriations, so the 2025 average uses 11 months. The 2026 average is partial (Jan–Oct) and must be refreshed once the year is complete.

## Matching rules

### Request panel (P05): `data/interim/requests.parquet`, built by `make build` / `python -m dap.build.requests`
**Unit:** one row per request for a Major Disaster (DR) or Emergency (EM) declaration, keyed by FEMA's `declarationRequestNumber`. That gives **4,914 requests: 3,611 approved (2,950 DR, 661 EM) and 1,303 denied (881 DR, 422 EM).**

| Rule | Detail |
|---|---|
| Approvals | From Disaster Declarations Summaries, collapsed from declaration × area to one row per `disasterNumber`. Request number, request date, incident ID and declaration date are the same on every row of a disaster (checked). `n_designated_areas` and `n_counties` count the area rows. |
| Denials | From Declaration Denials, one row per turndown. The decision date is `requestStatusDate`; the incident start is `requestedIncidentBeginDate` (falling back to `incidentBeginDate`). |
| Combining | The two are stacked. No request number or incident ID appears in both, which the code checks. |
| Excluded | Fire Management (FM) grants, which follow a separate process and have no denial records. FemaWeb's 5 extra DRs are pre-1980 Micronesia typhoons (its state code "FM"), missing from the Summaries and irrelevant here. |
| Programs | `prog_ih/ia/pa/hm` record what was **declared** for approvals and what was **requested** for denials, so they are not directly comparable. |
| Hazard groups | 29 raw incident types are grouped into severe_storm, flood, tropical, winter, fire, drought, geologic, biological and other (under 5% "other"). `covid` = Biological, decided 2020–23. FEMA codes some man-made events as "Fire" (the 2001 terrorist attacks: DR-1391 NY, EM-3168 VA, EM-3169 NJ; plant and pipeline explosions such as San Bruno 2010); any "Fire" whose incident name contains "explosion" is moved to `other` (added in P15). |
| Timing | `decision_days` = decision date − request date. `timing_valid` requires a request year ≥ 1980 (earlier request dates are copies of the decision date) and a lag ≥ 0. That gives 3,566 valid rows. |
| Flags | `flag_bad_request_date` (2 rows: MO request 37, 2000, which has no request date; KS denial 99067, dated year 0999). `flag_negative_lag` (11 rows, mostly −1 to −10 days; two look like year typos: VT 89037 at −353 and AZ 3057 at −520). Both are excluded from timing analyses only. |
| Same-event later approval | `later_approved_request` links a denial to a later approval with the same state and hazard group, an incident start within **7 days**, and a decision on or after the denial. This catches successful appeals and requests denied as one type but approved as the other (e.g. FL Hurricane Gustav 2008: EM denied, DR approved). There are 34 links, 15 since 1996. A 120-day window gave 152 links, mostly separate storms, so it was rejected. FEMA does not publish appeal links, so this is a heuristic. |
| Scope variables | `state_or_dc` (50 states + DC, vs. territories) and `tribal`. The headline approval rate (DR requests, states + DC, non-tribal, requested 1980 or later) is **80.6%** (n = 2,673). |

### Analysis table (P11): `data/processed/requests_analysis.parquet`, built by `make build` (requests → damage → politics)
One row per request (4,914), combining the request panel (P05), damage measures (P09) and the political variables below. The main estimation sample is `request_type == "major_disaster"`, `state_or_dc`, not `tribal`, `request_year >= 1996` (n = 2,052).

| Variable | Definition |
|---|---|
| `president`, `admin`, `pres_party` | President in office on the **decision date**, i.e. who decided. Inauguration day goes to the incoming president. `admin` is a short label (Clinton … Trump II). |
| `admin_changed` | The request was made under one president and decided under the next. There are 12 since 1996, including several Biden-era requests decided (mostly denied) under Trump II in 2025. |
| `prev_election`, `prev_margin_dr`, `prev_winner` | The state's presidential result in the most recent presidential election before the **request date**, using actual election days. Margin = (D − R) ÷ total votes, in points. |
| `abs_margin`, `swing3`, `swing5`, `swing10`, `swing` | \|margin\| and flags for under 3, 5 or 10 points. `swing` = `swing5` (the default). 16% of the main sample are swing5 requests, 11% swing3, 34% swing10. |
| `state_won_by_pres_party` | The state voted for the president's party in that election (an "aligned" or "core" state). |
| `gov_party`, `gov_copartisan` | Governor's party on the request date (DC: mayor). Co-partisan = same party as the president; independent governors count as not co-partisan. |
| `pres_election_year`, `midterm_year`, `days_to_next_election` | Calendar year of the decision is a presidential (or midterm) election year. Days from the decision to the next federal general election. |
| `congress`, `sen_d/sen_r/sen_i`, `sen_copartisan` | Congress in session on the request date. Number of the state's senators in the president's party, with independents counted as Democrats because all of them since 1979 caucused with the Democrats. NaN for DC. |
| `sen_on_approps`, `sen_on_hsgac`, `sen_on_epw`, `sen_on_fema_committee` | A senator from the state sat on Appropriations, HSGAC, EPW, or any of the three, in that Congress. NaN before the 103rd Congress (1993) and for DC. |

**Raw comparisons, main sample, no controls (not findings):** approval is 80.8% for swing5 states vs. 84.8% for others; 86.7% when the governor is co-partisan vs. 81.9% when not; 85.3% in states won by the president's party vs. 82.5%; and 84.5% in presidential election years vs. 84.0%. P13 adds damage, hazard and state controls.

### Exploratory profile (P12)
The full profile is in [reports/eda/p12_profile.md](reports/eda/p12_profile.md), with tables in `reports/tables/p12_*.csv`. Notes for the models:
- **Pending requests are not observed.** Neither OpenFEMA dataset lists requests still awaiting a decision, so the most recent months only include requests already decided. That understates decision times and may shift approval rates for 2025–26. P17 (timing) and P20 (2025–26) must treat this as right-censoring. One option is to estimate the number pending from the gaps in FEMA's request numbers.
- **Collinearity:** `state_won_by_pres_party` and `sen_copartisan` correlate at 0.61, so don't put both in a model as headline variables. `swing` and `gov_copartisan` correlate at only −0.07, so both can be tested together.
- **Hazard differences:** drought has 0 of 9 approved and "other" 10%, while tropical storms are approved 94% of the time. Hazard fixed effects are essential. NOAA damage for winter storms is very low (median 0.09× the threshold), consistent with P09.
- **Skew:** damage and aid are heavily right-skewed (NOAA mean $384M vs. median $14.7M), so use log(1 + x).

### Decision timing (P17): `src/dap/models/timing.py`

- **Data cut:** the earlier of the last decision date in Declarations Summaries and in Declaration Denials (7 Oct 2026 at this refresh; denials are published with a lag). Decisions after the cut count as not yet made.
- **Horizon:** only requests made at least 180 days before the cut are used, and waits are censored at 180 days. This handles the unobserved pending requests (see P12 above) except for requests made before the cutoff that are still pending, which are missing entirely. Among decided requests, the share that waited over 180 days is under 1% for most administrations, 2.5% for Biden and 4.3% for Trump II. The gaps in FEMA request numbers were not used to estimate the number pending.
- **Administration for timing:** the president in office while the request waits. Requests that straddle an inauguration (15 requests) are split into two episodes, with the second left-truncated at the inauguration. This differs from the approval models, which use the president on the decision date.

### Robustness definitions (P19): `src/dap/models/robustness.py`

- **Catastrophes:** [data/reference/catastrophes.csv](data/reference/catastrophes.csv) lists the costliest US tropical cyclones of 2004–2024 from NOAA NCEI's Billion-Dollar Weather and Climate Disasters list (https://www.ncei.noaa.gov/access/billions/events/US/1980-2024, retrieved 2026-12-02), plus the January 2025 Los Angeles fires (FEMA DR-4856-CA). Requests match on the storm name as a whole word in `incident_name`, the incident's start year and the hazard group, so storms that reuse a name (Tropical Storm Charley 1998, TD Ida 2009, Tropical Storm Maria 2011) are not caught. 70 main-sample requests are flagged.
- **Alternative swing definitions,** all built from the MEDSL margins:
  - `close8`: the state's two-party share in the previous election was 46–54%, which is National Popular Vote's "closely divided" band (https://www.nationalpopularvote.com/node/484 and /node/431, retrieved 2026-12-02). NPV reports that 94–100% of general-election campaign events in 2008–2024 fell in states in roughly this band.
  - `avg2`: the average D − R margin over the previous two elections is under 5 points.
  - `flipped`: the winning party changed at one of the previous two elections.
  - **Not used:** a cited per-cycle list of campaign battleground states was found only for 2016 (NPV, 12 states with 10+ events) and 2024 (7 states). Those two cycles cover requests made only under the Trump administrations, so using the lists would break the even treatment of administrations.
- **COVID-19:** the 167 COVID-19 requests (Trump I: 57 major disasters and 108 emergencies; Biden: 2 major disasters) have no NOAA hazard, so they are outside every damage-controlled model already. The robustness check drops all requests made in 2020 instead. The descriptive by-administration timing and approval tables, which do include COVID declarations, are also shown without them.

### 2025–26 reporting (P20), retrieved 2026-12-02

These sources give context for the 2025–26 comparison. Their figures use their own definitions and are **not** inputs to any model.

| Source | Date | What it reports |
|---|---|---|
| AP analysis (D. A. Lieb & M.K. Wildeman), via [WBUR](https://www.wbur.org/news/2026/07/16/trump-disaster-aid-requests-democratic-states-massachusetts) | 2026-07-16 | Trump II approved 80% of requests from Republican governors and about 60% from Democratic governors. Average approval took "a month and a half", vs about three weeks under Trump I and Biden and under two weeks before them. 70% of approvals took at least a month. About 65 approvals and more than two dozen denials. Data back to 1989; the start point (request or incident date) and the handling of pending requests are not stated. |
| E&E News, T. Frank, ["It's three times harder for blue states…"](https://www.eenews.net/articles/its-three-times-harder-for-blue-states-to-get-disaster-funding-under-trump) | 2026-03-23 | 23% of requests from "blue" states (Democratic governor and two Democratic senators) approved vs 89% from "red" states. Decisions averaged 80 vs 39 days. 15 requests had no decision, the oldest dating to 26 Nov. Under Trump I, 93% vs 89%. |
| A. Rumbach, ["An Update on FEMA's Disaster Declaration Activity"](https://andrewrumbach.substack.com/p/an-update-on-femas-disaster-declaration) (Substack, OpenFEMA) | 2026-06-20 | Denial rate "nearly 30%" vs about 15% before. 47 days to approval vs 11, and 120 days to denial vs 46. Requests still waiting are excluded. |
| AP via [Insurance Journal](https://www.insurancejournal.com/news/east/2025/10/27/845154.htm) | 2025-10-27 | Denials for Maryland (appeal, May floods; the state cited $33.7M, "more than three times its threshold"), Vermont (July floods, after a wait of more than nine weeks), Illinois (IA for July storms) and Alaska (PA for a fire). White House statement: Trump "provides a more thorough review of disaster declaration requests than any Administration has before him." |
| Tennessee Lookout, via [WWNO](https://www.wwno.org/coastal-desk/2026-02-26/how-long-does-it-take-to-get-federal-assistance-after-a-disaster-longer-than-it-used-to) | 2026-02-26 | From disaster to declaration: median 32 days for 1985–Oct 2025, and 67 days over the last five years. FEMA's decision process "is not public record". |
| FEMA Review Council: [Bipartisan Policy Center](https://bipartisanpolicy.org/issue-brief/fema-reform-comparing-the-review-councils-recommendations-and-congressional-proposals/) (2026-05-26) and [National League of Cities](https://www.nlc.org/article/2026/05/14/fema-review-council-final-report-signals-major-shift-in-federal-disaster-policy/) (2026-05-14) | 2026-05 | The Council was created by EO 14180 (January 2025) and approved its final report, with 10 recommendations, on 7 May 2026.<br>**Thresholds:** it "discussed increasing" the FY2026 indicator (BPC gives $1.97 per capita; the FY2026 Federal Register notice, 91 FR 61430, sets $1.94, which is the value used throughout this project) and leaves the door open to new declaration thresholds, without a final figure. An April 2025 FEMA "rebalancing" memo had proposed a higher PA indicator; per BPC, a CRS analysis found that 70% of 2024 disasters with a PA request would not meet a quadrupled threshold.<br>**Proposed programs:** RAPID parametric PA (50% of estimated needs up front, rising to 75%) and an HMGP replacement with a 50% federal floor.<br>**Legislation:** H.R. 4669 (FEMA Act) was reported by House T&I 57–3 in September 2025 and has not had a floor vote. No adoption of the report had been reported by May 2026. |

**Not used:** the KUOW (NPR affiliate) tally cited by Axios on 2025-07-10, because the Axios page could not be retrieved to check it. CRS IN12693 (also refused the fetch) is cited only through BPC.

### Panel validation (P06)
**Counts vs. published figures.** [data/reference/fema_published_counts.csv](data/reference/fema_published_counts.csv) holds 31 published benchmarks, each with its source and tolerance, and `tests/test_counts.py` checks them all. They all pass:
- **FEMA's own table, "Number of Declarations Per Calendar Year since 1998"** (fema.gov, last modified 2008-04-30; read from the UNT End-of-Term web archive): major disaster and emergency counts for calendar 1998–2007. **All 20 cells match exactly.**
- **CRS R42702 (2017-08-28)**, period averages and single years, with a 3% or ±3 tolerance: 1953–2016 average 35.7 (CRS 35.8); 1960s 18.4 (18.6); 1990s 46.0 (45.8); 2000–09 56.0 (57.1; earlier CRS editions say 56); 2010–16 60.4 (58.7, the largest gap at +2.9%); emergencies 1974–2016 8.8 (8.8) and 2010–16 10.6 (10.6); 2011 = 99 (CRS 97); 2012 DR+EM = 63 (64). The small differences for recent years likely reflect declarations FEMA added or reclassified after CRS pulled its data in 2017. CRS also counted from fema.gov rather than OpenFEMA.
- **CRS IF12834 (2024-12-02)**, fiscal-year averages: FY1979–88 24.9 (CRS 25) and FY1988–97 39.1 (CRS 39).

**Denial coverage.** There is no published year-by-year count of denials to check against. The internal checks are:
- Every year from 1953 has major-disaster denials (5–24 a year since 1980), with no gaps or sudden drop-offs.
- The denied share for states and DC averages 32% in 1980–95 and 16% in 1996–2026, in line with the rise in approval rates reported in the research literature.
- Requested-program flags for denials are blank before 1992, 40% filled in 1992, and at least 80% filled from 1993.

**Rules set here** (constants in `src/dap/build/requests.py`):
- `DENIAL_RELIABLE_START = 1980`: denial outcomes are used from 1980, the same year request dates become usable. Denials from before 1980 exist but are excluded, because their request dates are copies of the decision date and their completeness can't be checked.
- `PROGRAM_FLAGS_START = 1993`: analyses comparing requested programs for denials start in 1993.
- The main window, 1996–2026, is inside both.

**Figure:** `reports/figures/p06_requests_per_year.png` shows major-disaster requests per year, approved vs. denied, with the denied share and the coverage cutoffs marked.

### Damage linkage (P09): `data/interim/requests_damage.parquet`, built by `python -m dap.build.damage`
One row per request (4,914), with the request panel plus these columns:

| Measure | Rule |
|---|---|
| NOAA match | NOAA events in the **same state** whose begin date falls in **[incident begin − 3 days, incident end + 3 days]**. A missing end date means begin + 7 days, an end date before the begin date means begin, and windows are **capped at 60 days** (146 requests from 1996 on, flagged `noaa_window_capped`). Only NOAA event types that fit the request's hazard group count: severe storm or flood → convective + flood types; tropical → tropical + flood + convective; winter → winter types + flood; fire → Wildfire, Dense Smoke, High/Strong Wind; drought → Drought/Heat; geologic → Tsunami, Debris Flow, Volcanic, Avalanche. NOAA has no earthquake, biological (COVID) or "other" hazards, so those requests get `noaa_hazard_covered = False` and NaN damage. |
| NOAA sums | `noaa_events`, `noaa_dmg_2025` (property + crops, 2025 $), `noaa_dmg_property_2025`, `noaa_events_with_damage`, `noaa_deaths`, `noaa_injuries`, `noaa_areas` (distinct counties + zones), `noaa_counties`. If events matched but all damage fields are blank, damage = $0. If no events matched, damage = $0 and `noaa_events` = 0. |
| Per capita and threshold | `state_pop` = state population in the incident year (states + DC only). `noaa_dmg_pc_2025` = NOAA damage per resident. `pc_threshold` = FEMA statewide indicator for the FY of the decision date, or of the incident start from FY2024 (the FEMA rule change). `pc_threshold_2025` converts it with CPI-U for the calendar year before the FY. `noaa_ratio_to_threshold` = damage per capita ÷ threshold, both in 2025 $. |
| FEMA PA | `pa_fed_2025` = sum of federal share obligated across PA projects (2025 $, by declaration year). `pa_fed_pc_2025` and `pa_ratio_to_threshold` follow from it. **Approved requests with PA data only (declared 1998 on). PA exists only because a request was approved, so it must never be used as a control in approval models.** It serves as a severity check and for the aid models. |
| Flags | `noaa_full_coverage` (incident 1996 or later). `flag_noaa_zero_or_missing` (hazard covered but NOAA damage ≤ $0). `flag_noaa_below_pa` (FEMA's federal PA share alone exceeds NOAA's total damage, so NOAA clearly undercounts). |

**What the results show (DR requests, states + DC, non-tribal, requested 1996+, n = 2,052):**
- 95% are for hazards NOAA covers. The other 96 are COVID, earthquakes and "other".
- Of the covered requests, 89% have NOAA damage above $0, and 4% match no NOAA events.
- **The median of NOAA damage per resident ÷ FEMA's indicator is 2.20 for approved requests and 0.56 for denied ones.** Damage clearly separates the outcomes, which supports the matching.
- Spot checks: Katrina in LA ($87 bn NOAA, 817 deaths), Katrina in MS ($43 bn), Harvey ($67 bn) and Ike ($22 bn) are captured. **Sandy in NY ($0.02 bn NOAA vs. $20.8 bn in federal PA) and the 2025 LA wildfires (about $0 NOAA) are not.** Both are flagged `flag_noaa_below_pa`.
- **For 48% of approved requests with PA data, federal PA alone exceeds NOAA's total damage.** By hazard: winter 77%, fire 52%, flood 51%, severe storm 46%, tropical 35%. NOAA's estimates mostly leave out public-infrastructure, debris and emergency-response costs, which make up most of what FEMA's indicator measures. Rank correlation of NOAA damage with PA: 0.43.
- **What this means for the analysis:** NOAA damage relative to the threshold is a **noisy severity proxy, not FEMA's damage test.** The approval models should therefore (a) use log damage per capita, plus deaths, injuries and number of counties hit, as controls, (b) include `flag_noaa_zero_or_missing` as a control, and (c) in P19, rerun with deaths and counts only, and drop requests where NOAA is implausibly low. Measurement error in the damage control would bias the political coefficients only if it is correlated with politics, so P19 should check whether NOAA undercounting varies with the political variables.
- **Not done at state level:** the NWS zone–county crosswalk. All matching is by state, which needs no county mapping. Zone-based events (about 40%) are already included through their state. The crosswalk is only needed for the county-level stretch goal (S01).
- Figure: `reports/figures/p09_damage_linkage.png`.

## State explorer export (P23, 2026-12-03)

`make app` (`src/dap/viz/explorer.py`) writes `app/data.json` from `data/processed/requests_analysis.parquet`: 3,425 requests filed 1980–2026 by states, DC and territories (tribal requests excluded), one record each. Damage ÷ indicator is shown only where NOAA covers the hazard (`noaa_full_coverage`), days to decision only where `timing_valid`, PA in 2025 $. Comparison figures in the app are raw rates for the 50 states and DC, not damage-adjusted. Data cut 2026-11-26; pending requests are not published by FEMA and so are absent.

## Release dataset and website (S04, 2026-12-04)

`make dataset` (`src/dap/release.py`) exports `data/processed/requests_analysis.parquet` unchanged in content to `dataset/declared_requests.{csv,parquet}`: 4,914 rows × 84 columns, decisions 2 May 1953 to 26 November 2026. Whole-number float columns (counts, Senate seats) become integers, other floats are rounded to 6 decimals and timestamps to dates. `dataset/codebook.csv` and `dataset/README.md` define every column (the export fails if a column is undocumented), with the analysis-sample filters and caveats; `dataset/index.html` is the same page for the website. License CC BY 4.0 (`dataset/LICENSE`).

Building the release found one labelling error, now fixed in `dap.build.politics`: the 932 requests decided before 20 January 1977 had been labelled with the Carter administration, because the presidents table starts in 1977 and earlier dates fell back to its first row. They now have no president, and the president-dependent variables (`gov_copartisan`, `state_won_by_pres_party`, `sen_copartisan`) are missing for them. Every analysis uses requests from 1980 on, so no table, figure or reported number changes; six requests filed under Ford in January 1977 and decided under Carter are now flagged `admin_changed`.

`make site` (`src/dap/site.py`, standard library only) assembles `_site/`: the landing page `site/index.html`, `report/index.html` at `/report/`, the state explorer at `/explorer/` and the dataset at `/data/`. `.github/workflows/pages.yml` deploys it to GitHub Pages; pushes deploy only while the repository is public.
