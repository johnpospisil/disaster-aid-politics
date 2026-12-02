# P19: Robustness suite, results note

**Question:** do the P13 (approval), P15 (PA dollars) and P17 (timing) results hold under other reasonable analysis choices?

**Design:**
- Every alternative is applied to all three models and to every administration in the same way.
- **One at a time:** 11 variants, each changing one choice from the main specification. Each covers all five political variables, pooled and by administration.
- **Specification curve:** the full grid of 6 swing definitions × 4 damage measures × 4 samples, for the swing-state and co-partisan-governor estimates. That is 96 specifications per model.
- The main specification reproduces the published estimates exactly (approval n = 1,924; PPML n = 1,329; Cox n = 1,917).

## Alternatives

| Choice | Main | Alternatives |
|---|---|---|
| **Swing definition** | Previous presidential margin < 5 pts (312 requests, 16%) | Margin < 3 (211); margin < 10 (663); two-party share 46–54%, National Popular Vote's "closely divided" band (512); average margin over two elections < 5 (382); flipped at one of the last two elections (489) |
| **Damage measure** | NOAA property + crop damage per capita ÷ statewide indicator, with a $0 flag, deaths and counties | NOAA property damage only; the other functional form (approval and timing: log damage and log population as separate controls; PPML, whose main form is that: the ratio); no NOAA dollars at all (deaths, counties, number of events) |
| **Sample** | All requests | Without catastrophes (70 requests: the costliest hurricanes of 2004–2024 and the 2025 LA fires); without requests made in 2020 (56) |

**Two definitions asked for in the plan can't be used as stated:**
- **Battleground lists.** Cited per-cycle lists of campaign battleground states exist only for 2016 and 2024. Those cycles cover requests made only under the two Trump administrations, so a list-based variable would compare only one president's terms. The NPV two-party band stands in. It is the rule NPV uses for the states where 94–100% of 2008–2024 campaign events took place.
- **FEMA PA obligations as the damage measure.** PA obligations exist only for approved declarations. They can't control for damage in the approval model, and they are the outcome of the PPML model. They are used in the one place they fit: time to approval among approved requests, where they give the same null results as NOAA damage.

**COVID-19:** COVID declarations have no NOAA hazard, so they are already outside every damage-controlled sample. In those models the check drops requests made in 2020, FEMA's COVID workload year. The descriptive tables, which do include COVID declarations, are shown below without them.

## Pooled results

| Estimate | Main | Range over the 11 one-at-a-time variants | p < 0.05 in | What moves it |
|---|---|---|---|---|
| **Approval:** governor in president's party | +3.3 pts (p = 0.057) | +3.1 to +3.9 | 3 of 11 | Nothing much; p is 0.02–0.08 throughout |
| **Approval:** swing state | −5.2 pts (p = 0.15) | −6.1 to −0.2 | 0 of 11 | Wider definitions shrink it (margin < 10: −0.2) |
| **Approval:** other political variables | all p > 0.3 | — | 0 of 33 | — |
| **PA dollars:** governor in president's party | +34% (p = 0.005) | +11% to +36% | 10 of 11 | **Dropping catastrophes: +11%, p = 0.44** |
| **PA dollars:** election year | +46% (p < 0.001) | +35% to +53% | 11 of 11 | Holds, including without catastrophes (+35%, p = 0.01) |
| **PA dollars:** senator on a FEMA committee | +34% (p = 0.050) | +26% to +41% | 3 of 11 | Not significant under any other swing definition or sample |
| **PA dollars:** swing state | −14% (p = 0.70) | −15% to +27% | 0 of 11 | — |
| **Timing:** election year | HR 0.87 (p = 0.002) | 0.86 to 0.91 | 10 of 11 | **Dropping 2020: 0.91, p = 0.08** |
| **Timing:** other political variables | all p > 0.07 | — | 0 of 44 | — |

**Across the 96-specification grid:**
- **Approval:**
  - The co-partisan-governor estimate is positive in every specification, between +2.9 and +4.3 points (median +3.5). Half of the specifications have p < 0.05, and p never exceeds 0.13.
  - The swing estimate is negative in 88% of specifications (median −4.1), but only 2 of 96 have p < 0.05.
- **PA dollars:**
  - The co-partisan-governor estimate has a median of +33% with the catastrophes included and +11% without them.
  - The swing estimate changes sign with the definition.
- **Timing:** both estimates stay close to HR 1. Only 2 of the 192 have p < 0.05.

## By administration

This counts how many of the 11 variants give p < 0.05, and whether the estimate survives Holm correction across that model's 30 administration × variable tests. Only cells with at least 4 of 11 are listed:

| Model | Administration | Variable | p < 0.05 in | Estimate (median, range) | Survives Holm in |
|---|---|---|---|---|---|
| Approval | Clinton | State voted for president's party | 10 of 11 | +12 pts (+7 to +16) | 0 |
| Approval | Bush 43 | State voted for president's party | 4 of 11 | +12 pts (+8 to +15) | 0 |
| Approval | Obama | Swing state | 7 of 11 | −19 pts (−23 to 0) | 1 |
| Approval | Biden | Swing state | 9 of 11 | −23 pts (−30 to −17) | 1 |
| Approval | Trump I | Election year | 6 of 11 | −17 pts | 1 |
| PA dollars | Obama | Governor in president's party | 11 of 11 | +79% (+41% to +91%) | 9 |
| PA dollars | Biden | Governor in president's party | 10 of 11 | +92% (+44% to +107%) | 9 |
| PA dollars | Obama | Senator on a FEMA committee | 10 of 11 | +76% | 0 |
| PA dollars | Obama | Election year | 10 of 11 | +60% | 0 |
| PA dollars | Biden | State voted for president's party | 5 of 11 | +24% | 0 |
| PA dollars | Trump II | Swing state | 6 of 11 | +223% (+213% to +3,655%) | 2 |
| Timing | Clinton | Election year | 10 of 11 | HR 0.74 | 0 |
| Timing | Trump I | Election year | 10 of 10 | HR 0.55 | 6 |
| Timing | Obama | Swing state | 8 of 11 | HR 0.62 (0.56–0.88) | 1 |
| Timing | Biden | Swing state | 9 of 11 | HR 0.53 | 0 |
| Timing | Biden | State voted for president's party | 10 of 11 | HR 1.78 | 3 |
| Timing | Bush 43 | Swing state | 7 of 11 | HR 1.27 | 0 |

**Notes on these cells:**
- **Obama and Biden, co-partisan governors and PA dollars.** These are the estimates that survive Holm most often. The two variants where they fail are the ones P15 flagged:
  - Without catastrophes, Obama's falls to +41% (Holm p = 0.26) and Biden's to +44% (p = 0.17).
  - Biden's also falls when damage enters as the ratio (+51%, Holm p = 0.19).

  PPML weights declarations by dollars, so a few large co-partisan disasters can carry these estimates.
- **Trump I, election year and timing.** This is the 2020 effect. Without 2020, Trump I has no election-year requests left (hence 10 of 10).
- **Trump II, swing state and PA dollars.** This rests on 66 declarations whose PA obligations are still accruing. The estimates (up to +3,655%) are not credible effect sizes.
- **Obama, swing state and timing** (the open question from P17). It holds under the 3-point and two-election-average definitions (HR 0.64) but not under the 10-point, two-party-band or flipped definitions (HR 0.70–0.88, p > 0.06). It survives Holm in only 1 of 11 variants. It is not a stable finding.
- **Approval, swing state.** The estimates are negative under both Obama and Biden, both Democratic administrations. They survive Holm in only one variant each, and under the other four administrations no variant gives p < 0.05.

## COVID-19 and the descriptive tables

| Administration | Median days to decision | Decided in 30 days | Raw approval |
|---|---|---|---|
| Trump I, all requests | 16 | 72% | 89.1% |
| Trump I, without COVID-19 | **21** | 66% | 86.7% |
| Biden, all / without COVID-19 | 20 / 20 | 72% / 72% | 84.3% / 84.3% |

COVID-19 declarations were decided faster than other requests. Without them, Trump I's median wait was 21 days, about the same as Biden's (20), not shorter. Trump I's raw approval rate falls by 2.4 points. The damage-adjusted comparisons in P13 and P17 are unaffected, because COVID was never in those samples.

## Reading

- **The approval results are stable.** The co-partisan-governor association with approval is small (+3 to +4 points) and consistently positive, but borderline: it never reaches p < 0.01 and is not significant in half of the specifications. No other political variable is associated with approval in any specification.
- **The PA-dollar results depend on a handful of disasters.** The co-partisan PA gap rests on the catastrophes. The election-year PA gap does not: it holds without catastrophes and without 2020.
- **The election-year timing gap rests on 2020.**
- **Swing-state status is not associated with approval, PA dollars or decision time.** This holds under any of the six definitions.
- **By administration,** the estimates that hold across variants point in different directions and come from different administrations of both parties:
  - Clinton: more approval for states that voted for him.
  - Obama and Biden: lower approval and slower decisions for swing states, and more PA for co-partisan governors' states.
  - Biden: faster decisions for states that voted for him.
  - Trump I: slower decisions in 2020.

  With 30 tests per model and variant, a few such patterns are expected by chance. Only the Obama and Biden co-partisan PA estimates survive correction in most variants, and those fail without the catastrophes.
- These are associations, not evidence of intent. They are conditional on observed damage, which NOAA measures with error.

Full output: [p19_robustness_output.txt](p19_robustness_output.txt). Tables: `reports/tables/p19_*.csv` (oat = one-at-a-time, spec_curve, coverage, covid, timing_pa). Figures: `reports/figures/chart6_spec_curve.png`, `p19_robustness_oat.png`, `p19_robustness_admin.png`.
