# Damage or Politics? What Predicts Federal Disaster Declarations, 1980–2026

When a disaster overwhelms a state, its governor asks the President for a federal declaration. Does a state's political importance, or its governor's alignment with the president, predict whether that request is approved, how much aid follows and how fast, once damage is accounted for? This project tests that for every administration from 1980 to 2026, the same way for each. It uses every request on record, denials included: 4,914 major-disaster and emergency requests, of which 3,611 were approved and 1,303 turned down.

## Findings

- **Damage, not politics, decides most requests.** Across 1,924 major-disaster requests from 1996 to 2026, recorded damage and deaths are by far the strongest predictors of approval.
- **Political variables matter little, and the small associations are fragile.** A governor from the president's party is associated with approval about 3 points higher (+2.9 to +4.3 across 96 specifications; p from 0.01 to 0.12). Swing states are not approved more often under any of six definitions.
- **Aid dollars follow damage.** The co-partisan-governor gap in Public Assistance dollars rests on a handful of catastrophes, under administrations of both parties, and disappears without them.
- **Decisions have slowed under each recent administration.** The median wait from request to decision rose from about a week (Reagan to Clinton) to 11–12 days (Bush 43, Obama), 16 (Trump I), 20 (Biden) and 50 (Trump II, requests to April 2026).
- **2025–26 is the largest departure from the historical pattern.** Against a model fitted only on earlier years, Trump II's first 445 days were approved at 69% versus 87% predicted, with the shortfall among other-party governors. Obama's first 445 days ran above prediction (92% vs 80%), with the excess among co-partisan governors.
- **These are associations, not evidence of intent.** NOAA's damage figures are a noisy stand-in for FEMA's own assessments, and FEMA weighs information these data do not contain.

Damage-controlled models cover 1996–2026, because NOAA recorded only hail, wind and tornadoes before 1996; aid models cover 1999–2026. All dollars are 2025 dollars (CPI-U). Data include decisions made up to 26 November 2026; requests still pending are not published by FEMA and so are not included.

**Online:** [project site](https://johnpospisil.github.io/disaster-aid-politics/) · [report](https://johnpospisil.github.io/disaster-aid-politics/report/) · [state explorer](https://johnpospisil.github.io/disaster-aid-politics/explorer/) · [dataset](https://johnpospisil.github.io/disaster-aid-politics/data/) (live once the repository is public and GitHub Pages is on; see [Website](#website)).

## Outputs

| Output | Where |
|---|---|
| Report (methods, results by administration, robustness, limitations) | `report/index.html`, built by `make report` from [report/index.qmd](report/index.qmd) |
| Figures (PNG + SVG, alt text in the index) | [reports/figures/](reports/figures/README.md) |
| Model notes and full output | [reports/models/](reports/models/) |
| Estimates as CSV | [reports/tables/](reports/tables/) |
| State explorer: every request by state on one timeline | [app/](app/) (`python -m http.server -d app`, then open `localhost:8000/#TX`) |
| Release dataset: one row per request, CSV + parquet, codebook, CC BY 4.0 | [dataset/](dataset/README.md), built by `make dataset` |
| Validation of every number in the report | [reports/validation/p24_validation.md](reports/validation/p24_validation.md) |
| Sources, licenses, retrieval dates, matching rules | [DATA.md](DATA.md) |

## Reproduce

Requirements: macOS or Linux, [uv](https://docs.astral.sh/uv/), [Quarto](https://quarto.org/) 1.4 or later, `make`, and an internet connection for the first run. uv installs Python 3.12 and the locked dependencies.

```bash
make setup   # uv sync: Python 3.12 and the locked environment
make all     # download → build → models → figures → report → app → validate → dataset → site
make test    # pytest: data, models, figures and every number quoted in the report
```

A from-scratch run (fresh clone, empty `data/`) downloads about 570 MB, uses about 1.5 GB of disk including the Python environment, and took 5–9 minutes end to end in two runs on a recent Mac with a fast connection; with downloads cached, rebuilding everything after them takes under 3 minutes.

**Data freeze.** OpenFEMA keeps publishing new decisions, so the build keeps only decisions made on or before 26 November 2026, and Public Assistance projects first obligated by 1 December 2026, the cut of the data this release was built from. A rebuild from a later download therefore reproduces the release and passes the pinned tests. To update the analysis to the latest data, run `DAP_FREEZE=latest make all` (or give a date) and re-pin the tests; see [DATA.md](DATA.md).

| Command | What it does |
|---|---|
| `make ingest-fema` | OpenFEMA declarations, denials, Public Assistance and Housing Assistance (full-file parquet exports) |
| `make ingest-noaa` | NOAA Storm Events details, 1980–2026; damage strings parsed and adjusted to 2025 $ |
| `make ingest-ref` | FEMA indicators and CPI-U (from `data/reference/`), Census population, election and Congress data |
| `make build` | Request panel → NOAA damage linkage → political variables → `data/processed/requests_analysis.parquet` |
| `make models` | Approval logit, aid PPML, timing (Kaplan–Meier, Cox), threshold RD, robustness grid, 2025–26 comparison |
| `make figures` | The six report charts plus supporting figures, and the aid map (PNG, SVG, HTML) |
| `make report` | Renders the Quarto report to a single self-contained HTML file |
| `make app` | Exports the state explorer's data |
| `make validate` | Checks every number quoted in the report against the outputs |
| `make dataset` | Exports the release dataset, codebook and data page to `dataset/` |
| `make site` | Assembles the website in `_site/` from committed files (standard library only) |

`make ref-thresholds` rebuilds `data/reference/pc_thresholds.csv` from the Federal Register; it is not part of `make all`, because the committed table is the cited reference.

## Website

The site is static: a landing page ([site/index.html](site/index.html)), the rendered report, the state explorer and the dataset page. `make site` copies them into `_site/`, and [.github/workflows/pages.yml](.github/workflows/pages.yml) publishes that folder to GitHub Pages on each push that changes them. The rendered `report/index.html` is committed for this reason: rebuilding it needs the full data download. To switch it on, make the repository public, then choose Settings → Pages → Source: GitHub Actions and run the workflow once from the Actions tab. To preview locally: `make site && python3 -m http.server -d _site`.

## Dataset

[dataset/](dataset/README.md) holds the analysis table as released: 4,914 requests (1,303 denied) × 84 columns, decisions to 26 November 2026, with a codebook, the analysis-sample filters and the caveats that matter most (NOAA damage is a proxy, Public Assistance exists only for approvals). For a DOI, connect the repository to [Zenodo](https://zenodo.org/account/settings/github/) and publish a GitHub release; Zenodo archives the release and reads [CITATION.cff](CITATION.cff).

## License and citation

Code: [MIT](LICENSE). Dataset, report, figures and tables: [CC BY 4.0](dataset/LICENSE). Source data keep their own terms ([DATA.md](DATA.md#licenses-and-terms-of-use)). This project uses data from FEMA's OpenFEMA, but is not endorsed by FEMA. FEMA cannot vouch for analyses derived from these data. To cite, use [CITATION.cff](CITATION.cff) (GitHub's "Cite this repository").

## Layout

- `src/dap/ingest/`: scripted, cached downloads
- `src/dap/build/`: request panel, damage linkage, politics variables
- `src/dap/models/`: approval, aid, timing, threshold RD, robustness, 2025–26 comparison
- `src/dap/viz/`: shared chart theme, figures, maps, state explorer export
- `src/dap/validate.py`: report claim, coverage and neutrality checks
- `src/dap/release.py`, `src/dap/site.py`: release dataset and website
- `dataset/`, `site/`: release dataset and landing page (committed)
- `data/reference/`: small hand-curated tables, each row or file cited (committed); `data/raw`, `data/interim` and `data/processed` are rebuilt and not committed
- `tests/`: pytest suite

## Neutrality

Every model is run pooled and separately for each administration, and each administration is presented the same way, with its party labelled alike. The report describes associations, never intent, and lists what it does not claim. `make validate` scans the report, this README, the figure index, the app, the landing page, the dataset README and the distribution drafts for intent language and fails on anything new.
