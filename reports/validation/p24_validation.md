# P24 validation report

*Run 2026-12-03 on the final outputs. Re-run with `uv run python -m dap.validate` (writes `p24_claims.csv`, `p24_coverage.csv` and `p24_language.csv` here). `tests/test_validate.py` fails if any claim, coverage or language check regresses.*

## Overall assessment: share with noted caveats

After the fixes below, every number quoted in the report matches the outputs: 116 of 116 claims, 28 of them recomputed independently from `data/processed/requests_analysis.parquet` rather than read from `reports/tables/`. Every by-administration output covers every administration in its window. The methods fit the question, and the report already states the caveats it needs (listed at the end). Seven issues were found and fixed. None changes a headline finding. One was a neutrality gap: a governor-party pattern under Obama that the report had not mentioned.

## Methodology review

- **Question and unit.** The unit is a request (approved declarations and denials stacked). That is the correct denominator for approval rates, and it avoids the survivorship problem of studying declarations alone. Denials are covered from 1980 with no gaps (P06).
- **Damage control.** NOAA Storm Events is a public proxy for FEMA's preliminary damage assessments, which are not public. It covers all hazards only from 1996, so every damage-controlled model uses 1996–2026, and the report says so wherever administrations are compared. Where NOAA under-records (Sandy in New York, the 2025 Los Angeles fires), political variables can absorb mismeasured damage. The report states this, and P19 reruns the models without dollar damage and without catastrophes.
- **Comparison baselines.** Administrations are compared on the same model with administration fixed effects, through damage-adjusted approval (every request scored under each administration). The 2025–26 comparison uses a model fitted only on earlier data, applied identically to the first 445 days of every administration since Bush 43. Clinton is excluded only because his term began before the 1996 window.
- **Incomplete periods.** Pending requests are not published, so recent waits are understated. Timing uses a common data cut (7 Oct 2026), a 180-day horizon and Kaplan–Meier estimates that treat undecided requests as censored. The 2025–26 windows are the same length for every administration.
- **Multiple testing.** By-administration estimates carry Holm and Benjamini–Hochberg adjustments. No approval estimate survives Holm in the main specification. The report presents chance patterns as such.
- **Selection on outcome.** Political variables are measured on the request date, before the decision. Aid models condition on approval, which is stated, and are read as "dollars given a declaration".

## Issues found (all fixed)

1. **[Medium] FY2026 indicator misquoted.** The report said "$1.97 per resident in FY2026". That figure came from a BPC brief. The FY2026 Federal Register notice in `pc_thresholds.csv` (91 FR 61430, document 2026-19855, for incidents from 1 Oct 2025) gives **$1.94**. $1.94 also matches a CPI step from FY2025's $1.89 (+2.6%); $1.97 would need +4.2%. The Federal Register API confirms the notice and its coverage, but its full text was rate-limited during this check. Fix: the report now reads the value from the reference table, and DATA.md notes the discrepancy. The models already used $1.94.
2. **[Medium, neutrality] Obama's governor-party pattern was not reported.** The report described Trump II's shortfall among other-party governors but not the mirror pattern. Obama's first 15 months ran above prediction (92% vs 80%), and the excess was among **co-partisan** governors: 95% observed vs 82% expected, above the 68–91% interval. Other-party governors' requests under Obama were approved about as predicted. Fix: added to the key findings and the 2025–26 section, worded the same way as the Trump II result.
3. **[Medium] Region split not reproducible.** "71% vs 90%" (other-party vs co-partisan governors, Trump II, regions with both kinds of governor) could not be reproduced from the final data. It recomputes to **67% (24 of 36) vs 89% (55 of 62)**. The Regions 1, 2 and 9 figure (3 of 11) reproduces. Fix: `expected.region_split()` now saves `p20_region_split.csv`, the report reads it, and a correction note is added to `reports/models/p20_expected.md`.
4. **[Low] Rounding inconsistency.** The text gave Trump II's expected approval for other-party governors as 86%, but the value is 85.5% and the report's own table shows 85%. Fix: the text is now computed from the table.
5. **[Low] Stale interval.** Trump II's damage-adjusted approval interval was quoted as 69–83%. On the final model, after the P15 hazard reclassification, it is 68–83%. The values were computed inside the figure script and never saved. Fix: they are now saved to `p13_adjusted_approval.csv` (by `approval.main` and the chart-2 script), the report reads them, and `reports/models/p17_timing.md` has a correction note.
6. **[Low, completeness] Borderline RD result omitted.** The jump at the threshold is larger in states that voted for the president's party (+22 vs −2 points, difference p = 0.054). This was in the P18 notes but not the report, which said only that political gaps near the line are null. That statement is still true of the local gaps (all p > 0.19). Fix: the report now states the jump difference as a borderline result among five tested.
7. **[Low] Stale test count** ("177 tests"). Fix: replaced with a description of what the tests check.

## Calculation spot-checks (selection; full list in `p24_claims.csv`)

| Claim | Report | Recomputed | How |
|---|---|---|---|
| Requests in the stacked table | 4,914 | 4,914 | parquet |
| Approval model n; approval rate 1996–2026 | 1,924; 85% | 1,924; 85.1% | refit from parquet |
| Co-partisan governor AME | +3.3 pts (p = 0.057) | +3.29 (0.0566) | table |
| Spec curve range, 96 specs | +2.9 to +4.3, p 0.01–0.12 | +2.89 to +4.25, p 0.013–0.12 | table |
| PPML sample and total | 1,329; $162 bn | 1,329; $161.6 bn | parquet |
| Top 1% of declarations' share of PA | about half | 52.3% | parquet |
| Katrina (LA) + Sandy (NY) share | about a quarter | 26.6% | parquet |
| Sandy NY: NOAA damage vs federal PA | $25 m vs $20.8 bn | $24.6 m vs $20.8 bn | parquet |
| New York PA per NOAA dollar | $3.89 | $3.89 | table and parquet |
| 10 largest declarations span both parties | yes | yes (both) | parquet |
| Median days: Bush 43, Obama, Trump I, Biden, Trump II | 11–12, 16, 20, 50 | 11, 12, 16, 20, 50 | table |
| COVID-19 requests under Trump I | 51 | 51 | table and parquet |
| Election years: declarations vs other years | 48 vs 44 | 47.9 vs 43.6 (47.9 recomputed from the parquet) | table and parquet |
| Damage-adjusted approval by administration | 86/84/86/88/86/77% | 85.6/83.6/86.4/87.8/85.9/76.6% | refit from parquet |
| Trump II approval vs expected | 69% vs 87% (77–94) | 68.6% vs 87.1% (77.1–94.3) | table |
| Trump II raw governor-party gap | 29 pts | 29.1 (table), 29.1 (parquet) | both |
| RD jump; density p; balance | +11.5 pts; 0.60; 1 of 7 | +11.47; 0.598; 1 of 7 | table |

Sums and denominators: the PA total equals the sum of state totals in the map table (`test_maps.py`). Approval rates use requests as the denominator throughout. Annual counts match FEMA's published counts (`test_counts.py`, P06).

## Neutrality check

- **Coverage:** all 8 by-administration outputs (approval, PPML, Cox, Kaplan–Meier, RD, the one-at-a-time robustness runs, 2025–26 cohorts, raw governor-party rates) include every administration in their window (`p24_coverage.csv`).
- **Presentation:** every by-administration table in the report labels each president's party the same way, and every administration gets the same columns. The administration figures use one colour for all administrations, with no party colours.
- **Language:** a scan of the report, README, figure index and app for intent words (favoring, reward, punish, target, politicize, bias, red/blue states and others) finds three hits, all acceptable: a negation ("does not show … favoring"), an attributed White House quotation that the report says the data cannot test, and "bias" in its statistical sense. They are allow-listed in the test, and any new hit fails it.
- **Balance of findings:** departures are now reported in both directions and for administrations of both parties: Trump II below prediction and Obama above it, each with its governor-party pattern; PA catastrophes under Obama, Bush 43, Trump I and Biden; the Clinton, Obama and Biden by-administration patterns. The slowing of decisions is described as spanning administrations of both parties, which the medians support (Bush 43 11, Obama 12, Trump I 16, Biden 20, Trump II 50).
- **"Clearest departure" for 2025–26:** Trump II is the largest departure in size (−18 points, 2.4× the expected denials, simulated p < 0.001). Obama's is +11 points (0.43× the expected denials, p ≈ 0.001), and the key findings now give both.

## Visualization review

Figures were checked in P21: colour-vision validation, finding-stating titles, source notes and alt text. In this pass:

- Each chart caption's numbers match the tables (covered by the claims for chart 2, the map and the RD).
- Bar charts start at zero, log and square-root scales are labelled, and no chart uses two y-axes.
- The state explorer (P23) labels its comparisons as raw, not damage-adjusted.

## Suggested improvements (not done; candidates for P25 review)

1. Use FEMA preliminary damage assessments (published for many declarations from about 2008) as a second damage measure. This is the single largest gain in identification.
2. Within 2025–26, model governor party and FEMA region jointly with more seasons of data, since the two overlap heavily now.
3. Re-run the 2025–26 comparison once pending requests are decided. The Trump II figures may move.
4. Ask the reviewer whether "state voted for the president's party" near the threshold (the borderline +24-point jump difference) deserves its own pre-registered test.

## Required caveats for readers (all present in the report)

- Associations, not intent. Nothing shows why a request was approved or denied.
- NOAA damage is a noisy stand-in for FEMA's own assessments, and misses some catastrophes almost entirely.
- Damage-controlled comparisons cover 1996–2026 (aid 1999–2026). Clinton's window is partial, and Trump II's ends at the October 2026 data cut.
- Pending requests are not observed, so recent waits are understated and recent approval rates may move.
- In 2025–26, governor party overlaps with region, so the two cannot be fully separated within one administration.

## Addendum (P26, 2026-12-04)

The from-scratch rebuild for the release found a bug in the request panel: program flags (IH, IA, PA, HM) were taken from the first county row of each declaration instead of "declared for any area". Fixing it added 63 declarations with recorded Public Assistance to the aid-dollar sample (1,329 → 1,392; $162 bn → $164 bn). The aid estimates moved slightly, and no conclusion changed: co-partisan governor +34% → +33%; without the 10 largest +14% → +13% (still n.s.); equal weights +4% → +1%; election year +46% → +44% (+35% without catastrophes, unchanged); the same three by-administration estimates survive Benjamini–Hochberg, now each failing after dropping 1–2 events (was 1–3); national PA per NOAA dollar 25¢ → 24¢. Approval, timing, threshold and 2025–26 results do not use the flags and are unchanged. The report now computes these numbers from the tables, the validator and pinned tests carry the new values, and the reviewer memo was updated. All 116 claims pass.
