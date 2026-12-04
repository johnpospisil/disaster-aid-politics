# P17: Decision timing, results note

**Question:** how long do states wait between asking for a major-disaster declaration and getting a decision, and does the wait vary with the administration or with political alignment?

**Sample:** major-disaster requests from the 50 states + DC (non-tribal) with valid request dates, made from 1980 onward. The by-administration curves use all of them, with no damage control. The Cox models use the 1996–2026 main sample with the P13 damage controls (1,917 requests).

## Two data limits and how they are handled

1. **Pending requests are not in OpenFEMA.** A request appears only after it is decided, so recent requests show only the quick decisions. Two rules handle this:
   - **A common data cut of 7 Oct 2026.** This is the earlier of the last decision dates in the declarations file (26 Nov) and the denials file (7 Oct). Denials are published with a lag.
   - **A 180-day follow-up horizon.** Only requests made at least 180 days before the cut (by 10 Apr 2026) are kept, and a request undecided after 180 days counts as still waiting (censored).

   A request made before April 2026 that is still pending at the cut is missing altogether. Historically few requests wait that long: under 1% of decided requests for most administrations, 2.5% under Biden and 4.3% of the decided Trump II requests. So the most recent waits may still be understated. A 365-day horizon gives the same picture (Trump II median 47 days, from requests made by Oct 2025).
2. **Requests can straddle an inauguration.** A request's waiting time is attributed to the president in office while it waits. Its clock is split at inauguration day: the outgoing administration's stretch is censored at the handover, and the incoming administration's stretch enters there. This affected 15 requests. Political alignment is recomputed for each stretch. Political variables are measured at the request, not at the decision, which would condition on the outcome.

**Methods:**
- **Kaplan–Meier time to any decision**, with Aalen–Johansen cumulative incidence of approval and of denial, treated as competing outcomes.
- **Cause-specific Cox models** for three hazards: any decision, approval and denial. Hazard ratio (HR) > 1 means sooner. Controls are the P13 damage measures (NOAA damage ÷ threshold, a $0 flag, deaths, counties) and administration and FEMA-region indicators. The baseline hazard is stratified by hazard type, and SEs are clustered by state.
- **By administration:** the same models fitted separately for each administration, for any decision and approval. Denials per administration (20–81) are too few for about 20 parameters.

## Time to decision by administration (requests 1980 – Apr 2026)

| Administration | Requests | Median days (95% CI) | Decided in 30 days | Approved by day 180 | Denied by day 180 |
|---|---|---|---|---|---|
| Carter (from 1980) | 46 | 5 (2–9) | 79% | 48% | 50% |
| Reagan | 253 | 8 (7–9) | 86% | 65% | 35% |
| Bush 41 | 177 | 7 (6–8) | 92% | 78% | 22% |
| Clinton | 462 | 7 (5–8) | 85% | 79% | 20% |
| Bush 43 | 522 | 11 (9–12) | 84% | 82% | 17% |
| Obama | 535 | 12 (11–13) | 86% | 85% | 14% |
| Trump I | 285 | 16 (13–19) | 72% | 88% | 11% |
| Biden | 282 | 20 (19–21) | 72% | 85% | 13% |
| Trump II (to Apr 2026) | 70 | 50 (40–67) | 25% | 67% | 28% |

Damage-adjusted approval from the P13 logit, computed as the average predicted approval if every 1996–2026 request had been decided under that administration:

| Clinton | Bush 43 | Obama | Trump I | Biden | Trump II |
|---|---|---|---|---|---|
| 86% (80–90) | 84% (80–86) | 86% (83–89) | 88% (82–92) | 86% (81–89) | 77% (69–83) |

## Political variables (Cox, 1996–2026, hazard ratios with 95% CI)

| Variable | Any decision | p | Approval | p | Denial | p |
|---|---|---|---|---|---|---|
| Swing state (margin < 5) | 0.91 (0.79–1.05) | 0.18 | 0.89 | 0.19 | 1.00 | 1.00 |
| Governor in president's party | 0.99 (0.88–1.11) | 0.82 | 1.00 | 0.97 | 0.89 | 0.44 |
| State voted for president's party | 1.06 (0.94–1.19) | 0.36 | 1.06 | 0.39 | 1.11 | 0.43 |
| Senator on a FEMA committee | 1.02 (0.88–1.19) | 0.80 | 1.01 | 0.94 | 1.05 | 0.78 |
| Requested in a presidential election year | 0.87 (0.79–0.95) | 0.002 | 0.88 | 0.004 | 0.85 | 0.33 |
| log(1 + NOAA damage ÷ threshold) | 1.27 per log unit | <0.001 | 1.31 | <0.001 | 0.86 | 0.07 |
| log(1 + deaths) | 1.39 per log unit | <0.001 | 1.41 | <0.001 | 1.11 | 0.28 |

Without the raw controls, median waits barely differ by alignment:
- co-partisan governors 13 days vs 12;
- swing states 10 days vs 13.

## Reading

- **Waits have lengthened over time.** The median rose from about a week (Reagan to Clinton) to 11–12 days (Bush 43, Obama), 16 (Trump I), 20 (Biden) and 50 days for Trump II requests made through April 2026. The share decided within 30 days fell from 84–92% to 72% (Trump I, Biden) and 25% (Trump II).
- **Approval held steady from Clinton to Biden.** Damage-adjusted approval stayed between 84% and 88%. Trump II's is 77% (69–83%), with an interval that only just overlaps Bush 43's. Trump II covers fewer than two years, and pending requests are unobserved; P20 compares 2025–26 with the historical model.
- **Larger and deadlier disasters are decided sooner.** Each log unit of damage relative to the threshold raises the decision hazard by 27%, and each log unit of deaths by 39%.
- **No political variable shows a consistent timing pattern in the pooled models**, except presidential election years. Requests made in an election year were decided more slowly (HR 0.87, p = 0.002). Without 2020 requests (the COVID year) the HR is 0.91 (p = 0.08). Under Trump I the estimate is 2020 alone, and it is the one by-administration estimate that survives Holm correction. Under Clinton it is also below 1 (0.75), while under Bush 43, Obama and Biden it is 1.0–1.2. So this is mainly a 2020 effect.
- **By administration,** 7 of 28 any-decision estimates have p < 0.05 (1.4 expected by chance), and signs differ:
  - Swing states saw faster decisions under Bush 43 (HR 1.34) and slower ones under Obama (0.56) and Biden (0.51).
  - States that voted for the president's party saw faster decisions under Biden (1.84).

  Obama's swing-state estimate survives Benjamini–Hochberg correction (q = 0.04), and its approval-hazard version (0.43) also survives Holm. It holds when any one state is dropped. But it shows only after controls: the raw medians are 12 vs 11.5 days. Treat it as a pattern to recheck under alternative swing definitions in P19, not a finding.
- **Model checks:** the proportional-hazards test flags deaths (p < 0.001), the senator-on-committee variable (p = 0.004) and the $0 flag (p = 0.04). Their HRs are averages over the 180 days. The other political variables pass.
- These are associations, not evidence of intent. Decision time also reflects the state's paperwork, the size of the event and FEMA's workload, none of which is observed here.

Full output: [p17_timing_output.txt](p17_timing_output.txt). Tables: `reports/tables/p17_*.csv`. Figures: `reports/figures/chart2_admin_comparison.png`, `p17_timing_cif.png`, `p17_timing_hr.png`.


**P24 correction (2026-12-03):** rerun on the final model (after P15 reclassified 9/11 and other explosions as man-made), Trump II's damage-adjusted approval is 77% (68–83%); the other administrations are unchanged at the rounding shown. The saved values are in `reports/tables/p13_adjusted_approval.csv`.
