# Declared: Damage, Politics and Federal Disaster Declarations, 1980–2026

Do a state's political importance or alignment with the president predict whether FEMA disaster-declaration requests are approved, how fast, and how much aid follows, beyond what damage would justify? Tested across every administration since 1980.

Status: work in progress. See [CLAUDE.md](CLAUDE.md) for the build plan and [28-disaster-aid-politics.md](28-disaster-aid-politics.md) for the full spec.

## Reproduce

```bash
make setup   # uv sync (Python 3.12)
make test
make all     # ingest → build → models → figures → report
```

## Layout

- `src/dap/ingest/`: scripted downloads (OpenFEMA, NOAA Storm Events, thresholds, elections, population)
- `src/dap/build/`: request panel, damage linkage, politics variables
- `src/dap/models/`: approval logit, aid PPML, timing survival, threshold RD
- `src/dap/viz/`: shared theme, figures, maps
- `data/reference/`: small hand-curated, cited tables (committed)
- `reports/figures/`, `reports/tables/`: outputs
- `report/index.qmd`: the article
- `app/`: interactive state explorer (`index.html` + `data.json`, rebuilt by `make app`; open with any static server, e.g. `python -m http.server -d app`)

Data sources and provenance: [DATA.md](DATA.md).
