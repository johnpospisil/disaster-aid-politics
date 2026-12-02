# P15: Aid amounts (PPML), results note

**Sample:** approved major disasters in the 50 states + DC (non-tribal), requested 1999–2026, with the Public Assistance (PA) program declared, PA obligations observed and a hazard NOAA records. That gives n = 1,329 declarations with $161.6 bn of federal PA (2025 dollars) and a median of $15.1 M. COVID-19 declarations fall outside NOAA coverage and are excluded.

**Outcome:** the federal share obligated across all of a declaration's PA projects, in 2025 dollars (CPI-U).

**Model:** Poisson pseudo-maximum likelihood (PPML), a GLM with a log link. It estimates multiplicative effects on dollars without taking logs of the outcome. The controls are log(1 + NOAA damage), a $0-NOAA flag, log(1 + deaths), log(1 + counties hit) and log state population. The pooled model has state, hazard and administration fixed effects; the by-administration models use FEMA-region and hazard fixed effects. Standard errors are clustered by state. Effects are % differences in expected PA dollars, 100 × (exp(b) − 1).

**Why the variants matter:** PPML weights declarations by their dollars, and the largest 1% hold 51% of all PA. Katrina (LA) and Sandy (NY) alone account for about a quarter. NOAA also misses some of these badly: it records $25 M of damage for Sandy in New York, against $20.8 bn of PA. So every pooled result is shown three ways: the full PPML, the PPML without the 10 largest declarations, and OLS on log dollars, which gives each declaration equal weight.

## Pooled results (% difference in expected PA dollars, 95% CI)

| Variable | PPML | p | PPML without top 10 | p | log-OLS (equal weight) | p |
|---|---|---|---|---|---|---|
| Governor in president's party | +34 (+9 to +64) | 0.005 | +14 (−8 to +40) | 0.22 | +4 (−8 to +18) | 0.53 |
| Presidential election year | +46 (+23 to +73) | <0.001 | +21 (+2 to +42) | 0.03 | +10 (−3 to +26) | 0.14 |
| Senator on a FEMA committee | +34 (0 to +79) | 0.050 | +14 (−21 to +66) | 0.48 | +18 (−1 to +41) | 0.06 |
| Swing state (margin < 5) | −14 (−61 to +87) | 0.70 | +5 (−42 to +91) | 0.87 | +20 (−5 to +51) | 0.13 |
| State voted for president's party | −6 (−20 to +10) | 0.45 | −8 (−23 to +10) | 0.37 | −3 (−14 to +10) | 0.64 |
| log(1 + NOAA damage) | +19 per log unit | <0.001 | +24 | <0.001 | +14 | <0.001 |
| log(1 + deaths) | +96 per log unit | <0.001 | +58 | <0.001 | +66 | <0.001 |

Restricting to declarations decided at least two years before the data cut, so that PA obligations have had time to accrue, changes little (governor +36%, election year +45%).

## Reading
- **Damage and deaths predict aid dollars in every specification.**
- **The political associations with aid dollars depend on a few catastrophes.** The co-partisan governor gap is +34% in the full PPML. It falls to +14% (not significant) without the 10 largest declarations, and to +4% when every declaration counts equally. In the full sample it is carried by Sandy in New York (a Democratic governor under Obama, with NOAA recording almost none of the damage) and by other co-partisan catastrophes across administrations of both parties (Katrina MS, Ike and Harvey TX, Irma and Michael FL, Ida LA, Helene NC).
- **Presidential election years** stay positive without the top 10 (+21%, p = 0.03) but not with equal weights (+10%, n.s.). Several of the costliest hurricane seasons fell in election years (2004, 2008, 2012 with Sandy, 2020, 2024 with Helene). This is a weather calendar coinciding with an election calendar, and it is not evidence that dollars were timed to elections. P19 tests it further.
- **By administration**, 5 of 29 political estimates have p < 0.05 (1.5 expected by chance). Three survive Benjamini–Hochberg correction: Obama governor (+80%), Obama election year (+61%) and Biden governor (+94%). Each loses significance when that administration's 1–3 largest declarations are dropped: Sandy NY for Obama's governor estimate; Sandy NY and NJ for Obama's election year; Ida LA, Ian FL and Helene NC for Biden's governor estimate (see `p15_ppml_fragility.csv`). Under Trump I the governor estimate is −28% (n.s.), and under Bush 43 it is 0. These do not show a consistent pattern across administrations of either party.
- Clinton (n = 75, 1999–2000 only) and Trump II (n = 66, with obligations still accruing) have very wide intervals.
- These are associations conditional on noisy damage controls, not evidence of intent. When NOAA misses most of a catastrophe's damage, as with Sandy in New York, the political variables can pick up the gap. P19 repeats this with FEMA-based damage measures.

**Data change made in this prompt:** the 2001 terrorist attacks and other explosions that FEMA codes as "Fire" were reclassified as man-made (`hazard_group = other`; see DATA.md). Before the fix, 9/11 New York ($8.6 bn of PA) was treated as a wildfire with $0 NOAA damage. The P13 estimates were refreshed: the co-partisan governor approval gap is now +3.3 pp (p = 0.057).

Full output: [p15_ppml_output.txt](p15_ppml_output.txt). Tables: `reports/tables/p15_*.csv`. Figure: `reports/figures/p15_aid_ppml.png`.
