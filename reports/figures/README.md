# Final charts

The six charts for the report, built by `make figures` (`python -m dap.viz.figures`, `python -m dap.viz.maps`). Each is exported as PNG (200 dpi) and SVG.

**Shared theme:** `src/dap/viz/theme.py`.
- Blue `#257de0` and orange `#f47230` pass the dataviz palette validator's colour-vision checks (worst protan ΔE 26.6). Orange is below 3:1 contrast against white, so every orange series is also named in a legend or a direct label.
- Gray marks neutral or comparison values only (raw shares, expected values, other years).
- Signed numbers use a true minus sign.

| # | File | Title (the finding) | Alt text |
|---|---|---|---|
| Hero | [hero_approval_curves.png](hero_approval_curves.png) / [svg](hero_approval_curves.svg) | Damage moves approval far more than either political variable; the political gaps are a few points | Two panels of predicted approval against NOAA damage relative to FEMA's per-capita indicator (log scale), with 95% bands. Approval rises from about 70–78% at low damage to about 99% at 100× the indicator. Swing states sit about 5 points below other states, with overlapping bands. Same-party governors sit about 3 points above others, mostly below the indicator. |
| 2 | [chart2_admin_comparison.png](chart2_admin_comparison.png) / [svg](chart2_admin_comparison.svg) | Adjusted approval held at 84–88% until 2025, then 77%; median waits grew from 7 to 50 days | Two dot plots by administration, Carter to Trump II. Left: raw and damage-adjusted approval with 95% intervals. Adjusted approval is 84–88% from Clinton to Biden and 77% for Trump II. Right: median days from request to decision, rising from 5–8 days (Carter to Clinton) to 11, 12, 16, 20 and 50 days, with the share decided within 30 days. |
| 3 | [chart3_declarations_election_years.png](chart3_declarations_election_years.png) / [svg](chart3_declarations_election_years.svg) | Election years bring slightly more declarations, but no higher odds of approval | Bars of approved major-disaster declarations per year, 1980–2026, with presidential election years highlighted. Election years average 48 declarations (1.13× the local trend) vs 44 in other years. 2020 includes 57 COVID-19 declarations, shown hatched. |
| 4 | [chart4_aid_map.png](chart4_aid_map.png) / [svg](chart4_aid_map.svg) / [interactive html](chart4_aid_map.html) | Federal rebuilding aid ranged from 2¢ to $3.89 per dollar of recorded storm damage | Choropleth of federal Public Assistance per dollar of NOAA-recorded damage by state, 1999–2026 (national 24¢). The range runs from Arizona (2¢) to New York ($3.89). High values mostly reflect NOAA under-recording catastrophes such as Sandy. |
| 5 | [chart5_threshold_rd.png](chart5_threshold_rd.png) / [svg](chart5_threshold_rd.svg) | Approval appears to step up where NOAA damage crosses FEMA's per-capita indicator | Binned approval rates against NOAA damage relative to the indicator (log scale), with local-linear fits either side of 1×. The fitted jump is +11.5 points (robust 95% CI −0.2 to +24.7). A histogram below shows no bunching at the line. |
| 6 | [chart6_spec_curve.png](chart6_spec_curve.png) / [svg](chart6_spec_curve.svg) | Across 96 specifications, co-partisan governors see slightly higher approval; swing-state estimates stay null | Specification curves for the swing-state and same-party-governor estimates in three models (approval, PA dollars, time to decision), 96 specifications each. Approval: same-party estimates are all +2.9 to +4.3 points, half with p < 0.05; swing estimates centre on −4 points with 2 of 96 significant. The PA estimates for same-party governors step down when catastrophes are excluded. Timing estimates stay near a hazard ratio of 1. |

**Supporting figures** (model notes in `reports/models/`):
- `p13_approval_ame`, `p15_aid_ppml`
- `p17_timing_cif`, `p17_timing_hr`
- `p18_rd_checks`
- `p19_robustness_oat`, `p19_robustness_admin`
- `p20_observed_vs_expected`
- descriptive figures from P03–P12
