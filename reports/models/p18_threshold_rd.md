# P18: Threshold regression discontinuity, results note

**Question:** does approval jump where damage per capita crosses FEMA's statewide per-capita indicator? Near that line FEMA's discretion matters most, so do political variables shift approval there?

**Sample:** the P13 main approval sample. That is major-disaster requests from the 50 states + DC (non-tribal), requested 1996–2026, for hazards NOAA records. Only requests with NOAA damage > 0 are kept, so that the log ratio exists: n = 1,743, after dropping 211 with NOAA $0.

**Running variable:** log(NOAA damage per capita ÷ FEMA's statewide indicator for that fiscal year). The cutoff is 0, which is a ratio of 1×.

**What this design can and can't show.** FEMA applies the indicator to its own preliminary damage assessment of PA-eligible costs, not to NOAA's estimate, and it weighs the indicator alongside other factors. NOAA damage is therefore a noisy stand-in for the number FEMA compares with the line. A jump at 1× would mean approval rises where a public damage measure crosses the published threshold. Noise in that stand-in blurs any true jump, so this is a proxy RD and not a test of FEMA's rule. For the same reason, no one can sort requests to just above a NOAA-based line, so manipulation is not expected; the density test confirms there is none.

**Methods:**
- rdrobust local-linear RD: triangular kernel, MSE-optimal bandwidth, SEs clustered by state, with conventional and robust bias-corrected inference.
- rddensity test for bunching at the cutoff.
- Placebo cutoffs at 0.25×, 0.5×, 2× and 4×, each using only data on its own side of 1×.
- Covariate balance: the same RD with each control and political variable as the outcome.
- Sensitivity checks: half and double bandwidth, a quadratic fit, a uniform kernel, and a "donut" that drops requests within 10% of the line.

## Main result

| Estimate | Jump in approval | 95% CI | p |
|---|---|---|---|
| Conventional | **+11.5 pts** | +0.6 to +22.3 | 0.04 |
| Robust bias-corrected | +12.3 pts | −0.2 to +24.7 | 0.053 |

- The bandwidth is 1.93 log units, i.e. ratios from 0.15× to 6.9×, with 330 requests below the line and 617 above.
- Raw approval within that window is 76.1% below the line and 87.0% above.

**Density:** no bunching at the line (t = 0.53, p = 0.60).

**Placebo cutoffs:** no jump at 0.25×, 0.5×, 2× or 4× (all p > 0.4).

**Covariate balance:** requests just either side of the line look alike on deaths, counties hit and four of the five political variables. Presidential election year is lower just above the line (robust p = 0.04). That is 1 of 7 balance tests, about what chance alone would give.

**Sensitivity:**

| Specification | Jump (pts) | Robust p |
|---|---|---|
| Main (h = 1.93) | +11.5 | 0.053 |
| Half bandwidth | +12.7 | 0.25 |
| Double bandwidth | +9.3 | 0.04 |
| Quadratic | +12.6 | 0.053 |
| Uniform kernel | +12.6 | 0.03 |
| Donut (drop within 10% of the line) | +9.6 | 0.19 |

## Politics near the threshold

**Political gap in approval just below and just above 1×.** This is a local linear probability model within the main bandwidth, with triangular weights and state-clustered SEs. Gaps are in percentage points.

| Variable | Just below | Just above | Difference (p) |
|---|---|---|---|
| Swing state (margin < 5) | −0.5 | −6.0 | −5.4 (0.53) |
| Governor in president's party | −1.1 | +0.1 | +1.3 (0.83) |
| State voted for president's party | −5.0 | +3.1 | +8.1 (0.24) |
| Senator on a FEMA committee | −4.2 | −4.1 | +0.1 (0.99) |
| Presidential election year | −2.8 | +2.3 | +5.1 (0.51) |

None of these gaps is significant (all p > 0.19).

**Jump within political groups** (pooled bandwidth):
- The jump is larger for co-partisan governors (+18 vs +7 pts, difference p = 0.34).
- It is larger in states that voted for the president's party (+22 vs −2 pts, p = 0.054).
- It is larger for election-year requests (+19 vs +8, p = 0.35).
- It is smaller for swing states (+8 vs +12, p = 0.80).

None of the five differences is significant at 0.05, and these are five tests.

**By administration** (jump at the pooled bandwidth):

| Administration | Requests in window | Jump (pts) | p | Holm p |
|---|---|---|---|---|
| Clinton | 139 | −6 | 0.75 | 1.00 |
| Bush 43 | 259 | +14 | 0.28 | 1.00 |
| Obama | 261 | +9 | 0.37 | 1.00 |
| Trump I | 111 | +13 | 0.48 | 1.00 |
| Biden | 134 | +38 | 0.002 | 0.01 |
| Trump II | 43 | +11 | 0.64 | 1.00 |

## Reading

- **Approval appears to step up by about 11 points where NOAA damage crosses the indicator.** With a noisy damage measure, a jump of this size is plausible. The estimate is borderline, though. It is significant in the conventional, double-bandwidth and uniform-kernel versions, but not with half the bandwidth or with the donut. Read it as suggestive evidence that the published threshold matters, not as an established discontinuity.
- **The design passes its checks.** There is no bunching, no jump at the placebo cutoffs and balance on controls. The single imbalance, election year, is what chance would give across seven tests.
- **No political variable shifts approval near the threshold.** The near-threshold gaps for swing states and co-partisan governors are small and imprecise. They are consistent with the pooled P13 results: swing −5 pts (n.s.) and co-partisan governor +3 pts (p = 0.06).
- **By administration, the jump is positive in five of six, and only Biden's is significant** (+38 pts, Holm p = 0.01). It rests on 134 requests in the window: 54 below the line and 80 above. The other administrations' intervals are wide. This does not show any administration of one party behaving differently from the other.
- **The better running variable is not available here.** FEMA's preliminary damage assessments (published as notices from about 2008) contain the number FEMA actually compares with the indicator. Collecting them would make this a true RD; it is not attempted. FEMA's PA obligations can't stand in, because they exist only for approved requests.

Full output: [p18_rd_output.txt](p18_rd_output.txt). Tables: `reports/tables/p18_rd_*.csv`. Figures: `reports/figures/chart5_threshold_rd.png`, `reports/figures/p18_rd_checks.png`.
