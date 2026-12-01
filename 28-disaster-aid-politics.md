# Project 28: The Politics of Disaster Aid

**Backlog ID:** PO-5 · **Difficulty:** Medium · **Data access:** Open · **Estimated time:** 6 weeks

**Working title:** *Declared: Damage, Politics and Federal Disaster Declarations, 1980–2026*

**One-sentence pitch:** Use OpenFEMA's records of disaster declarations, denials and aid with NOAA's storm-damage data to test, across administrations of both parties, whether a state's political importance or alignment with the president predicts approval and aid amounts beyond what damage would justify.

---

## 0. Day-one access check ✅ DONE (2026-12-01; findings in DATA.md)
- [x] Query the OpenFEMA API for Disaster Declarations Summaries and check for a declaration denials dataset (**check its current name and coverage**).
- [x] Download Public Assistance Funded Projects Details and Individual Assistance datasets for a sample year.
- [x] Download the NOAA Storm Events database (CSV by year) and check damage-estimate fields.
- [x] Check FEMA's per-capita damage indicator thresholds by fiscal year (published in the Federal Register).

## 1. The question

**Primary:** Controlling for damage, are major disaster declaration requests more likely to be approved, and approved faster, for swing states or states governed by the president's party?

**Secondary:**
- **Aid amounts:** Public Assistance dollars per capita given damage, by political variables.
- **Timing:** days from request to decision, by administration and political alignment.
- **Election years:** do declarations rise in presidential election years?
- **Administrations:** how does each administration since 1980 compare (both parties)?
- **2025–26:** how do approval rates and timing compare with historical patterns? **Check reporting on 2025–26 denials and delays, and on proposals to restructure FEMA.**

**A finding that would be wrong if:** political variables have no predictive power once damage is controlled for, across administrations.

## 2. Why now
- Disaster aid has become politically contested, with high-profile disputes over delays, denials and the future of FEMA. Data across many administrations gives context that individual cases can't.
- Prior work: Garrett & Sobel, *The Political Economy of FEMA Disaster Payments* (Economic Inquiry, 2003); Reeves, *Political Disaster* (Journal of Politics, 2011), which found swing states received more declarations. Your contribution: **updated through 2026, using denials (not just approvals), with better damage controls.**

## 3. Data sources

| Source | What it gives you | Grain | Where |
|---|---|---|---|
| **OpenFEMA Disaster Declarations Summaries** | Every declaration: type, state, counties, incident dates, declaration date, programmes | declaration × county | fema.gov/openfema (open API) |
| **OpenFEMA declaration denials** | Denied requests and dates (check dataset) | request | OpenFEMA |
| **OpenFEMA Public Assistance / Individual Assistance** | Funded projects, dollars, registrations | project / county | OpenFEMA |
| **NOAA Storm Events** | Events with estimated property and crop damage, deaths, injuries | event × county | ncei.noaa.gov (open) |
| **Per-capita indicator thresholds** | FEMA's damage threshold for PA by year | year | Federal Register |
| **Election data** | State presidential margins (swing status), governor party, congressional delegation | state × year | MEDSL; NGA; public sources |
| **Census population** | State and county population by year | state × year | census.gov |

## 4. Building the dataset

1. **Request panel:** combine declarations and denials into one table of requests with outcomes (approved/denied), dates and type.
2. **Damage:** NOAA damage by state and incident period (inflation-adjusted), and damage per capita relative to FEMA's threshold.
3. **Politics:** swing status (previous presidential margin within X points), governor co-partisanship with the president, election year, Senate delegation on key committees.
4. **Checks:** compare annual declaration counts with FEMA's published counts; NOAA damage estimates are noisy, so flag events with missing damage.

## 5. Method

- **Approval models:** logistic regression of approval on damage relative to threshold, disaster type, state fixed effects and political variables; separately by administration.
- **Aid amounts:** Poisson/PPML on PA dollars with the same controls.
- **Timing:** survival model for time from request to decision.
- **Regression discontinuity:** around the per-capita damage threshold, do political variables shift the approval probability near the threshold (where discretion matters most)?

### Robustness
- Alternative swing definitions; different damage measures; excluding catastrophic events (e.g. Katrina, Maria) that are always approved; excluding COVID-19 declarations (2020).

### What you won't claim
Intent. Statistical associations can arise for many reasons; present results for all administrations evenly.

## 6. Charts

| # | Chart | Purpose |
|---|---|---|
| **Hero** | **Approval probability vs damage per capita, swing vs non-swing states** (fitted curves with bands) | The headline |
| 2 | Approval rates and decision times by administration | Historical comparison |
| 3 | Declarations per year with election years marked | Election-year pattern |
| 4 | Map: aid per capita relative to damage, by state | Visual |
| 5 | Near-threshold RD plot | Where discretion bites |

**Interactive:** pick a state and see its requests, approvals and denials with damage context.

## 7. Repo skeleton

```
disaster-aid-politics/
  README.md, DATA.md, Makefile, pyproject.toml, uv.lock
  src/dap/
    ingest/openfema.py, noaa_storms.py, thresholds.py, elections.py, population.py
    build/requests.py, damage.py, politics.py
    models/approval.py, aid_ppml.py, timing.py, threshold_rd.py
    viz/theme.py, figures.py, maps.py
  data/reference/pc_thresholds.csv (cited)
  tests/          # counts vs FEMA published, damage inflation, pinned estimates
  report/index.qmd
  app/
```

## 8. Milestones

| Week | Deliverable |
|---|---|
| 1 | OpenFEMA ingest; request panel |
| 2 | NOAA damage; politics variables |
| 3 | Approval and aid models; hero chart v1 |
| 4 | Timing and RD; administration comparisons |
| 5 | Article + state explorer |
| 6 | Review by a political scientist; publish |

## 9. Distribution
- Political science and emergency management communities, climate and disaster reporters, local reporters in affected states, r/PoliticalDiscussion, r/dataisbeautiful.

## 10. Risks and mitigations

| Risk | Mitigation |
|---|---|
| NOAA damage estimates are poor | Several damage measures; FEMA's own preliminary damage assessments where available |
| Denials data incomplete in early years | Restrict denial analyses to years with good coverage |
| Political sensitivity | Same analysis for all administrations; neutral framing |

## 11. Stretch goals
- County-level analysis of Individual Assistance approval rates.
- SBA disaster loans as another aid channel.
- Climate trend: rising declarations and costs over time.
