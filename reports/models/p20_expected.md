# P20: 2025–26 compared with the historical model, results note

**Question:** for requests made under the second Trump administration, are approval rates and decision times what the historical model predicts from damage, hazard, place and politics? Reporting in 2025–26 described more denials and longer waits; the cited sources are listed in [DATA.md](../../DATA.md#202526-reporting-p20-retrieved-2026-12-02).

## Design

The same test is run for every administration that began inside the 1996–2026 window, so Trump II is compared on the same terms as its four predecessors.

- **Window:** requests made in each administration's first 445 days (20 January to 10 April of the following year). The 10 April 2026 end date is the last request date that the 180-day timing horizon can fully observe before the 7 October 2026 data cut.
- **Training:** the model is fitted only on requests decided before that inauguration (from 1996).
- **Expected values:** the training model's predictions for the window's requests, using the predecessor's administration effect. In other words, they show what would have happened had the new administration decided like the one before it.
- **Intervals:** 95% prediction intervals from 2,000 simulations, combining parameter uncertainty (state-clustered covariance) with request-level outcome noise.
- **Approval model:** the P13 logit, but with FEMA-region instead of state effects, because early training periods are too short for state effects.
- **Timing model:** the P17 Cox model of time to any decision.

## Results

**Approval (major disasters, NOAA-covered hazards):**

| Administration | Window requests | Observed | Expected (95% PI) | Denials: observed / expected |
|---|---|---|---|---|
| Bush 43 | 55 | 80.0% | 85.8% (72.7–92.7) | 11 / 7.8 |
| Obama | 95 | **91.6%** | 80.4% (70.5–87.4) | 8 / 18.6 |
| Trump I | 67 | 91.0% | 85.3% (76.1–92.5) | 6 / 9.9 |
| Biden | 70 | 90.0% | 89.6% (80.0–95.7) | 7 / 7.3 |
| Trump II | 70 | **68.6%** | 87.1% (77.1–94.3) | 22 / 9.0 |

- Two administrations fall outside their intervals. Obama's window was approved above the model's prediction (fewer than half the expected denials). Trump II's was approved below it (about 2.4 times the expected denials). About 0.1% of simulations were as low as Trump II's observed rate.
- **Trump II's expectation doesn't depend on which predecessor is used.** Using any earlier administration's effect instead of Biden's gives expected approval of 84–89%.

**By governor party, relative to the president:**

| Administration | Governor in president's party: observed vs expected | Other governors: observed vs expected |
|---|---|---|
| Bush 43 | 75.7% vs 86.3% (70–95), n=37 | 88.9% vs 84.8% (67–94), n=18 |
| Obama | 94.7% vs 82.1% (68–91), n=57 | 86.8% vs 77.8% (63–89), n=38 |
| Trump I | 92.2% vs 86.5% (77–94), n=51 | 87.5% vs 81.3% (63–100), n=16 |
| Biden | 90.9% vs 89.2% (76–97), n=33 | 89.2% vs 90.0% (78–97), n=37 |
| Trump II | 83.8% vs 88.5% (76–97), n=37 | **51.5% vs 85.5% (70–97), n=33** |

- Under Trump II, requests from governors of the president's party were approved about as the model predicted. Requests from other governors were approved at 51.5% against 85.5% expected. That is outside the interval, with fewer than 0.05% of simulations as low. It also survives a Bonferroni correction for the 10 group comparisons.
- Obama's co-partisan group ran above its interval. No other group falls outside its interval.

**Time to decision (180-day horizon):**

| Administration | Median days: observed vs expected (95% PI) | Decided within 30 days: observed vs expected (95% PI) |
|---|---|---|
| Bush 43 | 8 vs 10 (7–14) | 93% vs 83% (73–91) |
| Obama | **17 vs 12 (9–14)** | 82% vs 82% (74–89) |
| Trump I | 19 vs 19 (13–30) | 67% vs 63% (51–75) |
| Biden | 19 vs 15 (11–20) | **87% vs 73% (63–83)** |
| Trump II | 49 vs 38 (22–70) | **24% vs 44% (31–57)** |

- **Trump II's expected median is already long (38 days).** Its window has more winter-storm requests (23% vs 9% under Biden) and more requests where NOAA records $0 damage, and both have historically waited longer. The observed median (49 days) is inside the interval, but the share decided within 30 days (24%) is below it.
- Waits were also longer than expected in Obama's window (median), and Bush 43's and Biden's windows were decided faster than expected (30-day share).

## Reported partisan gaps, set against history

Raw approval by governor party, for all major-disaster requests from states and DC (no damage control):

| | Carter | Reagan | Bush 41 | Clinton | Bush 43 | Obama | Trump I | Biden | Trump II |
|---|---|---|---|---|---|---|---|---|---|
| Co-partisan governor | 48% | 67% | 84% | 80% | 80% | 90% | 90% | 88% | **89%** |
| Other governor | 53% | 64% | 74% | 78% | 86% | 81% | 88% | 82% | **60%** |
| Gap (pts) | −5 | +3 | +11 | +2 | −5 | +8 | +2 | +5 | **+29** |

- These figures match the AP's July 2026 analysis (80% vs about 60%). The +29-point gap is outside the −5 to +11 range of every earlier administration since Carter.
- **Damage doesn't explain the gap:** both groups have similar NOAA damage ratios and $0 rates under Trump II.
- **Region and hazard overlap with governor party.** Under Trump II, FEMA Regions 1, 2 and 9 (New England, New York/New Jersey, and Arizona/California/Hawaii/Nevada) had almost no requests from co-partisan governors (2 in all). Requests from other-party governors there were approved 3 times out of 11, including the February 2026 winter storm in NY, MA and RI. In regions with both kinds of governor, approval is 71% (24 of 34) for other-party governors vs 90% (54 of 60) for co-partisans. So the gap shrinks but does not disappear.
- This overlap is why P13's within-Trump II model, which includes region effects, estimates only +5 points (p = 0.53, n = 99). Within one administration, these data can't fully separate governor party from region and event.

## Caveats

- **Pending requests are missing.** OpenFEMA lists only decided requests, so window requests still undecided at the 7 October 2026 cut are absent. E&E News counted 15 requests with no action in March 2026. If they are eventually approved, Trump II's observed rate is too low; if denied, too high.
- **The result doesn't depend on the window.** Using all Trump II requests decided by the cut (n = 104) gives 77.9% approval: 88.5% for co-partisan governors and 62.8% for others.
- **The comparison is conditional on observed damage, which NOAA measures with error.** NOAA records the January 2025 Los Angeles fires and several winter storms at $0, and FEMA's own preliminary damage assessments are not public.
- **The windows are short.** About 70 requests per administration means wide intervals, and more than one administration falls outside them on some measure (Obama above expected approval and slower than expected; Biden faster). One window outside its interval would be unremarkable. Trump II's other-governor shortfall stands out for its size.
- **These are associations.** They do not show why requests were denied or delayed. The White House has said there is "no politicization" of disaster decisions and that the President gives requests a "more thorough review"; neither claim can be tested with these data.

**Policy context (not modeled):**
- The FEMA Review Council's final report (7 May 2026, 10 recommendations) leaves room to raise the per-capita indicator and shift more of the cost of smaller disasters to states. No change had been adopted by the data cut.
- A higher indicator would lower the approval rates expected from these models for requests near today's threshold (see P18).

Full output: [p20_expected_output.txt](p20_expected_output.txt). Tables: `reports/tables/p20_*.csv` (approval, timing, gov_party, surprises: the denials the model rated most likely to be approved, for every window). Figure: `reports/figures/p20_observed_vs_expected.png`.


**P24 correction (2026-12-03):** recomputed on the final data (`reports/tables/p20_region_split.csv`), Trump II requests from other-party governors in regions with both kinds of governor were approved 67% of the time (24 of 36), against 89% (55 of 62) for co-partisans; Regions 1, 2 and 9 are unchanged (3 of 11). The expected other-party approval is 85.5%, shown as 85% (not 86%) in the report.
