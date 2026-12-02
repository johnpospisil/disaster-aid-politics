# CLAUDE.md — Disaster Aid Politics (Project 28 / PO-5)

Working title: *Declared: Damage, Politics and Federal Disaster Declarations, 1980–2026*.
Full project spec: [28-disaster-aid-politics.md](28-disaster-aid-politics.md). Read it before starting any prompt.

## Working rules

- **One prompt at a time.** Run the prompts below in order. When one is finished, tick its box using the format
  `- [x] ✅ DONE! **P01: Title.** _Done YYYY-MM-DD: one-line result._` and add "✅ DONE" to the phase heading once every item in that phase is done.
- **Commit and push after every prompt.** When a prompt is done (tests passing, box ticked), commit all its work on `main` with a message like `P02: Day-one access check` and push to GitHub (`origin` = github.com/johnpospisil/disaster-aid-politics, private). Never commit `data/raw`, `data/interim`, `data/processed` or secrets.
- **Visual links after every prompt.** At the end of each prompt, list every visual it created or updated (PNG/SVG figures, HTML charts, maps, the app, the report) as clickable markdown links to the files, e.g. [hero_approval_curves.png](reports/figures/hero_approval_curves.png). If a visual was published as an artifact, give that URL too. If no visuals were created, say "No visuals this prompt."
- **Stack:** Python 3.12, `uv` for environment and lockfile, package code in `src/dap/`, tests in `tests/` (pytest), `Makefile` targets for each pipeline stage. Use pandas/pyarrow, statsmodels, lifelines, rdrobust, geopandas, matplotlib + plotly. Use Quarto for `report/index.qmd`.
- **Data layout:** `data/raw/` (downloaded, never edited, git-ignored), `data/interim/`, `data/processed/` (parquet), `data/reference/` (small hand-curated CSVs with a cited source on every row or in DATA.md). Figures go to `reports/figures/`.
- **Reproducibility:** every download is scripted and cached; record source URL, retrieval date and row counts in `DATA.md`. No hand-edited data except in `data/reference/`.
- **Neutrality:** run every model for every administration and present them all the same way. Use neutral wording; describe associations, never intent (spec §5 "What you won't claim").
- **Analysis window (decided 2026-12-01):** the main damage-controlled models (approval, PPML, timing, RD) run on **1996–2026**, because NOAA before 1996 records only hail, wind and tornado. For 1980–95, report approval rates and timing descriptively, without a damage control. (FEMA PA obligations can't serve as a fallback there because PA project data starts with 1998–99 declarations, as P04 found.) Aid-amount models (PPML) run on 1999–2026 and IA analyses on 2002–2026. State this window plainly wherever administrations are compared.
- **Money:** all dollar figures inflation-adjusted to 2025 dollars (CPI-U), and labeled as such.
- **Charts:** follow the `dataviz` skill; one shared theme in `src/dap/viz/theme.py`.

## Prompts

### Phase 0 — Setup and access checks (spec §0) ✅ DONE

- [x] ✅ DONE! **P01: Repo scaffold.** Create the repo skeleton from spec §7 (`pyproject.toml` with uv, `Makefile`, `src/dap/` packages, `tests/`, `data/` folders, `.gitignore`, README.md and DATA.md stubs), run `git init`, and confirm `uv run pytest` passes on an empty test. _Done 2026-12-01: skeleton + 15 module stubs, Python 3.12 pinned, uv.lock created, git initialized (no commit yet); smoke test and ruff pass._
- [x] ✅ DONE! **P02: Day-one access check.** Query the OpenFEMA API: confirm the Disaster Declarations Summaries endpoint, find the current name and year coverage of the declaration denials dataset, and pull one sample year of Public Assistance Funded Projects Details and Individual Assistance data. Download one year of NOAA Storm Events details CSV and inspect the damage fields (`DAMAGE_PROPERTY`, `DAMAGE_CROPS` formats like "10K"). Write the findings (endpoints, fields, coverage, gaps) into DATA.md and tick the §0 boxes in the spec. _Done 2026-12-01: DeclarationDenials v1 (1,303 turndowns) stacks cleanly with Declarations Summaries (no shared request numbers); request→decision timing valid from 1980; NOAA before 1996 covers only hail/wind/tornado, so main damage-controlled models should run 1996–2026; threshold notices found for 2011–26 with gaps._
- [x] ✅ DONE! **P03: Reference tables.** Build `data/reference/pc_thresholds.csv` (FEMA statewide and countywide per-capita indicator by fiscal year, each row citing its Federal Register notice) and `data/reference/cpi_u.csv`. Add `src/dap/ingest/thresholds.py` to load them, and tests that check years are continuous and values increase over time. _Done 2026-12-01: 68 cited threshold rows (statewide FY1986–2027, countywide FY2002–2027) parsed from 52 FR notices + 1999 rule; CPI-U 1970–2026 from BLS/FRED; `to_real()`/`threshold_for()` helpers; 12 tests pass. Statewide bar lost 35% of real value 1986→2000, flat since._

### Phase 1 — OpenFEMA ingest and request panel (Week 1) ✅ DONE

- [x] ✅ DONE! **P04: OpenFEMA ingest.** Write `src/dap/ingest/openfema.py`: paginated, cached downloads of Declarations Summaries, declaration denials, PA Funded Projects Details and IA datasets (Housing Assistance / registrations summary) to `data/raw/openfema/`, saved as parquet. Add a `make ingest-fema` target. _Done 2026-12-01: 6 datasets via FEMA full-file parquet exports (paging was slow and its counts didn't match); all row counts match the catalog, no duplicate keys; PA covers 1998–2026 declarations and IA 2002–2026; manifest.json logs refresh dates and counts; 23 tests pass._
- [x] ✅ DONE! **P05: Request panel.** Write `src/dap/build/requests.py` to combine declarations (collapsed from declaration × county to one row per request) and denials into a single request-level table: state, incident type, incident begin/end, request date, decision date, outcome (approved/denied), declaration type (DR/EM/FM), programs. Document the matching rules in DATA.md. _Done 2026-12-02: 4,914 requests (3,611 approved / 1,303 denied, DR+EM); keys clean (no overlap); 80.6% DR approval rate for states+DC since 1980; 3,566 rows with valid timing; 34 same-event later approvals (appeals or a different declaration type) flagged; 9 new tests (32 total) pass._
- [x] ✅ DONE! **P06: Panel validation.** Test annual major-disaster declaration counts against FEMA's published annual counts (`tests/test_counts.py`). Report denial coverage by year and set the first year with reliable denial data. Create a figure showing requests per year split into approved and denied, with the coverage cutoff marked. _Done 2026-12-02: all 31 published benchmarks pass, including FEMA's 1998–2007 table matching exactly (20/20 cells) and CRS averages within 3%; denials have no gaps, are used from 1980 (program flags from 1993); denied share 32% (1980–95) vs 16% (1996–2026); requests-per-year figure._

### Phase 2 — Damage, population and politics (Week 2)

- [x] ✅ DONE! **P07: NOAA Storm Events ingest.** Write `src/dap/ingest/noaa_storms.py` to download all yearly details files 1980–2026, parse damage strings into dollars, and adjust to 2025 dollars. Test the parsing on cases like "1.5M", "0", "", "K". Save as parquet. _Done 2026-12-02: 2,001,966 events 1980–2026 (newest revision per year, 357 MB raw → 50 MB parquet); every damage string parses (K/M/B/H, blank = NaN); 2025 $ via CPI-U; ⚠️ NOAA records the Jan 2025 LA wildfires at $0 and has 2025 at only $4.9 bn, so P09/P19 need other damage measures; 21 new tests (85 total)._
- [x] ✅ DONE! **P08: Population.** Write `src/dap/ingest/population.py` for Census state and county population by year 1980–2026 (intercensal plus postcensal estimates), with a test that the state totals match national totals. _Done 2026-12-02: county + state population 1980–2025 from 5 Census sources (2026 copied forward from 2025); state sums match Census state rows exactly (1,836/1,836); 2 corrupted county lines in Census's 1990s file filled exactly; CT planning regions from 2020 noted for P09; 6 tests (91 total)._
- [x] ✅ DONE! **P09: Damage linkage.** Write `src/dap/build/damage.py` to link each request to NOAA damage by state, incident window (± a buffer you choose) and matching event types. Calculate damage per capita and the ratio of damage to the statewide per-capita threshold. Flag requests with no matching NOAA events or zero recorded damage. Create a scatter plot of NOAA damage vs. FEMA PA obligations as a sanity check. _Done 2026-12-02: NOAA events matched to each request by state, ±3-day window and hazard type; NOAA damage/capita ÷ FEMA threshold has median 2.20 for approved vs 0.56 for denied requests; for 48% of approved requests FEMA's federal PA exceeds NOAA's whole damage estimate (Sandy NY, 2025 LA fires), so NOAA is a noisy proxy and is flagged; PA added for aid models only; zone crosswalk deferred (state level doesn't need it); 6 tests (97 total)._
- [x] ✅ DONE! **P10: Election and politics data.** Write `src/dap/ingest/elections.py`, with sources in `data/reference/`: state presidential vote margins (MEDSL), governor party by state-year, the president's party by date, the Senate delegation, and membership on the committees that oversee FEMA (Homeland Security & Governmental Affairs; Appropriations). _Done 2026-12-02: presidential margins 1976–2024 (MEDSL, nominee votes summed across ballot lines); governors 1980–2026 (CSPP to 2011 + Wikidata after, 2 cited party-switch overrides; one governor per state per day; party counts match published tallies for 19 years); Senate delegations (Voteview); Senate committee seats 1993–2026 (Stewart & Woon + congress-legislators snapshots); 25 tests (122 total)._
- [ ] **P11: Politics variables.** Write `src/dap/build/politics.py` to attach to each request: swing status (previous presidential margin within 5 points, plus 3- and 10-point versions), governor co-partisan with the president, presidential and midterm election-year flags, administration, and committee representation. Save the final analysis table `data/processed/requests_analysis.parquet`.
- [ ] **P12: EDA.** Profile the analysis table (missing data, damage distributions, approval rates by type and administration). Create the descriptive charts: chart 3 (declarations per year with election years marked) and a first draft of chart 2 (approval rates and decision times by administration).

### Phase 3 — Approval and aid models (Week 3)

- [ ] **P13: Approval model.** Write `src/dap/models/approval.py`: logistic regression of approval on log damage relative to the threshold, disaster type, state fixed effects and political variables, with errors clustered by state. Fit it on the pooled data and separately for each administration. Save coefficient tables and average marginal effects to `reports/tables/`. Add a test that pins the key estimates.
- [ ] **P14: Hero chart v1.** Plot predicted approval probability against damage per capita, with fitted curves and 95% bands for swing and non-swing states (and for co-partisan and non-co-partisan governors as a second panel).
- [ ] **P15: Aid amounts (PPML).** Write `src/dap/models/aid_ppml.py`: PPML of PA dollars (2025 $) on the same controls, for approved major disasters. Create a coefficient plot by administration.
- [ ] **P16: Aid map.** Write `src/dap/viz/maps.py` and build chart 4, a choropleth of PA aid per capita relative to NOAA damage by state, as a static PNG and an interactive HTML version.

### Phase 4 — Timing, threshold RD and robustness (Week 4)

- [ ] **P17: Timing model.** Write `src/dap/models/timing.py`: Kaplan-Meier curves and a Cox model for days from request to decision, by administration and alignment, with denials and approvals as competing outcomes. Finish chart 2 (approval rates plus median decision days by administration).
- [ ] **P18: Threshold RD.** Write `src/dap/models/threshold_rd.py`: a regression discontinuity on damage per capita ÷ threshold around 1.0 (rdrobust, data-driven bandwidth). Test whether political variables shift approval near the threshold, and include density (McCrary) and placebo-cutoff checks. Create chart 5, the RD plot.
- [ ] **P19: Robustness suite.** Rerun the approval, PPML and timing models with alternative swing definitions (3/5/10 points; battleground lists), different damage measures (NOAA property only, property + crops, FEMA PA obligations), excluding catastrophic events (Katrina, Maria, etc.) and excluding COVID-19 declarations. Create a specification-curve chart of the swing and co-partisan effects.
- [ ] **P20: 2025–26 comparison.** Research reporting on 2025–26 denials, delays and FEMA restructuring proposals (cite sources in DATA.md). Compare 2025–26 approval rates and decision times with predictions from the historical model, showing observed vs. expected with intervals.

### Phase 5 — Report and state explorer (Week 5)

- [ ] **P21: Final figures.** Polish all six charts (hero plus 2–5 and the spec curve) with the shared theme, colorblind-safe palettes, titles that state the finding, and source notes. Export PNG and SVG.
- [ ] **P22: Report.** Write `report/index.qmd`, an article covering the question, data, methods, results by administration, robustness, limitations and the "what we won't claim" section, using the final figures and tables. Render it to HTML.
- [ ] **P23: State explorer.** Build the interactive in `app/`: pick a state and see a timeline of its requests, approvals and denials, with damage relative to the threshold, aid amounts and decision times. Publish it as an artifact and share the link.
- [ ] **P24: Validate the analysis.** Run the `data:validate-data` checks: methodology, recomputing the headline numbers, testing every claim in the report against the outputs, and a neutrality check across administrations. Fix any issues found.

### Phase 6 — Review and publish (Week 6)

- [ ] **P25: Reviewer packet.** Prepare a short methods memo and a list of questions for a political scientist to review, covering identification, the swing definition and the damage measures. Publish it as a shareable document.
- [ ] **P26: Release.** Finalize README.md (findings, how to reproduce with `make all`), DATA.md (sources, licenses, retrieval dates) and the full test suite. Confirm that `make all` rebuilds everything from scratch, and draft distribution posts for the channels in spec §9.

### Stretch (spec §11)

- [ ] **S01: County-level IA approval rates.**
- [ ] **S02: SBA disaster loans as a second aid channel.**
- [ ] **S03: Climate trend in declarations and inflation-adjusted costs over time.**
