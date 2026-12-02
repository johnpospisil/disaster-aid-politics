# P13: Approval models, results note

**Sample:** major-disaster requests from 50 states + DC, non-tribal, requested 1996–2026, for hazards NOAA records. That is n = 1,954; 1,924 are used after dropping fixed-effect levels where every request had the same outcome (DC and NV were always approved, and drought was always denied). The approval rate is 85.1%.

**Model:** a logit of approval on the political variables plus damage controls. The damage controls are log(1 + NOAA damage per capita ÷ FEMA statewide indicator), a flag for $0 NOAA damage, log(1 + deaths) and log(1 + counties hit). The pooled model has state, hazard and administration fixed effects; the by-administration models use FEMA-region and hazard fixed effects. Standard errors are clustered by state. Effects are average marginal effects in percentage points. A linear probability model with the same fixed effects is the robustness check.

## Pooled results (AME, pp, 95% CI)

| Variable | Logit AME | 95% CI | p | LPM |
|---|---|---|---|---|
| Damage: log(1 + ratio to threshold) | +6.7 | 5.0 to 8.4 | <0.001 | +4.2 |
| Deaths: log(1 + deaths) | +5.2 | 2.6 to 7.8 | <0.001 | +3.8 |
| NOAA damage = $0 | +6.0 | 1.9 to 10.2 | 0.005 | +5.4 |
| Governor in president's party | **+3.3** | −0.1 to 6.7 | **0.057** | +3.0 (p = 0.04) |
| Swing state (margin < 5) | −5.2 | −12.2 to 1.8 | 0.15 | −5.7 (p = 0.09) |
| State voted for president's party | +2.0 | −1.8 to 5.7 | 0.31 | +2.2 |
| Senator on a FEMA committee | +0.1 | −5.4 to 5.6 | 0.98 | −0.3 |
| Presidential election year | −1.6 | −5.2 to 2.0 | 0.37 | −1.4 |

## Reading
- **Damage and deaths are by far the strongest predictors.** The positive "$0 NOAA damage" coefficient fits P09: NOAA records $0 for some severe events it failed to measure (the 2025 LA fires, winter storms).
- **Governor co-partisanship** is the political variable closest to significance, and it is borderline: +3.3 pp (p = 0.057) in the logit and +3.0 pp (p = 0.04) in the LPM. The point estimate is positive in 5 of 6 administrations, Republican and Democratic alike; Bush 43 is the exception at −4.6. Treat it as a small, fragile association until the P19 robustness checks.
- **Swing states** are, if anything, *less* likely to be approved once damage is held constant. That is the opposite direction from Reeves (2011), whose result was about the number of declarations rather than approval of requests, and it is not significant here.
- **By administration:** 4 of 29 political estimates have p < 0.05, against about 1.5 expected by chance. They are Clinton (state voted for president's party, +12 pp), Obama (swing, −19 pp), Trump I (election year, −17 pp) and Biden (swing, −23 pp). **None survive Holm or Benjamini–Hochberg correction** (q ≥ 0.25), so they should not be reported as findings. Trump II (n = 99) is too small to say anything.
- These are associations conditional on the controls, not evidence of intent. NOAA damage is a noisy proxy (P09), and P19 tests how sensitive the results are to it.

**Revision (P15, 2026-12-02):** the 2001 terrorist attacks (DR-1391 NY, EM-3168 VA, EM-3169 NJ; FEMA incident type "Fire") and other explosions coded as fires are now classed as man-made (`hazard_group = other`) and leave the NOAA-covered sample. That removed two requests; the co-partisan governor estimate moved from +3.4 pp (p = 0.048) to +3.3 pp (p = 0.057). The by-administration results did not change.

Full output: [p13_approval_output.txt](p13_approval_output.txt). Tables: `reports/tables/p13_approval_*.csv`. Figure: `reports/figures/p13_approval_ame.png`.
