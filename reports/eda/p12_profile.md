# P12 data profile: requests_analysis.parquet

- Rows: 4,914 requests × 84 columns; key `request_number` unique: True
- Main sample (DR, states + DC, non-tribal, requested 1996+): 2,052 requests, decided 1996-01-11 to 2026-11-26
- Requests per state in the main sample: min 11, median 40, max 72 (OK 72, TX 70, NY 65, FL 63, KY 61)

## Missing data (main sample, columns > 1% null)

|                         |   null_rate |
|:------------------------|------------:|
| later_approved_type     |        1.00 |
| later_approved_request  |        1.00 |
| pa_ratio_to_threshold   |        0.29 |
| pa_fed_2025             |        0.29 |
| pa_projects             |        0.29 |
| pa_fed_pc_2025          |        0.29 |
| n_counties              |        0.16 |
| n_designated_areas      |        0.16 |
| disaster_number         |        0.16 |
| noaa_dmg_property_2025  |        0.06 |
| noaa_counties           |        0.05 |
| noaa_injuries           |        0.05 |
| noaa_events             |        0.05 |
| noaa_dmg_2025           |        0.05 |
| noaa_events_with_damage |        0.05 |
| noaa_ratio_to_threshold |        0.05 |
| noaa_dmg_pc_2025        |        0.05 |
| noaa_areas              |        0.05 |
| noaa_deaths             |        0.05 |
| incident_end            |        0.03 |

Structural gaps: PA fields exist only for approved requests from 1998 on. `disaster_number` and the county counts exist only for approvals. NOAA fields are NaN for hazards NOAA does not cover (biological, other, earthquake).

## Approval and decision time by administration (DR, states + DC, requested 1980+; raw, no controls)

| admin    | party   |   requests |   approval_rate |   ci_lo |   ci_hi |   days_median |   days_p90 |   days_median_approved |   days_median_denied |
|:---------|:--------|-----------:|----------------:|--------:|--------:|--------------:|-----------:|-----------------------:|---------------------:|
| Carter   | D       |         44 |            0.50 |    0.36 |    0.64 |          4.50 |      42.50 |                   1.00 |                13.50 |
| Reagan   | R       |        255 |            0.65 |    0.59 |    0.71 |          8.00 |      45.70 |                   5.00 |                19.00 |
| Bush 41  | R       |        180 |            0.78 |    0.72 |    0.84 |          7.00 |      24.30 |                   5.00 |                18.00 |
| Clinton  | D       |        464 |            0.79 |    0.75 |    0.82 |          7.00 |      42.00 |                   4.00 |                29.00 |
| Bush 43  | R       |        521 |            0.83 |    0.79 |    0.86 |         10.00 |      47.00 |                   8.00 |                49.50 |
| Obama    | D       |        535 |            0.85 |    0.82 |    0.88 |         12.00 |      40.00 |                  11.00 |                40.00 |
| Trump I  | R       |        284 |            0.89 |    0.85 |    0.92 |         16.00 |      68.00 |                  13.00 |                63.00 |
| Biden    | D       |        281 |            0.84 |    0.80 |    0.88 |         20.00 |      64.00 |                  19.00 |                52.00 |
| Trump II | R       |        109 |            0.76 |    0.67 |    0.83 |         42.00 |     148.00 |                  37.00 |               146.00 |

## By hazard group (main sample)

| hazard_group   |   requests |   approval |   median_ratio |   median_days |
|:---------------|-----------:|-----------:|---------------:|--------------:|
| severe_storm   |       1158 |       0.86 |           1.82 |         13.00 |
| flood          |        349 |       0.82 |           1.73 |         15.00 |
| tropical       |        197 |       0.94 |           6.62 |          3.00 |
| winter         |        156 |       0.84 |           0.09 |         17.50 |
| fire           |         80 |       0.69 |           0.92 |         18.00 |
| biological     |         51 |       1.00 |         nan    |          3.00 |
| other          |         31 |       0.10 |         nan    |         56.00 |
| geologic       |         21 |       0.86 |           0.00 |          9.00 |
| drought        |          9 |       0.00 |           0.00 |         73.00 |

## Numeric distributions (main sample)

|                         |   count |         mean |      min |        25% |         50% |         75% |           99% |            max |
|:------------------------|--------:|-------------:|---------:|-----------:|------------:|------------:|--------------:|---------------:|
| noaa_dmg_2025           | 1956.00 | 383727594.71 |     0.00 | 1468790.66 | 14722086.40 | 76785177.55 | 6090699978.60 | 86996579489.54 |
| noaa_ratio_to_threshold | 1956.00 |        34.62 |     0.00 |       0.20 |        1.74 |        8.45 |        467.55 |        9782.85 |
| noaa_deaths             | 1956.00 |         3.72 |     0.00 |       0.00 |        0.00 |        2.00 |         43.45 |         817.00 |
| noaa_counties           | 1956.00 |        27.46 |     0.00 |       3.00 |       19.00 |       44.00 |        110.00 |         234.00 |
| pa_fed_2025             | 1459.00 | 201927378.18 | 27670.38 | 6755837.42 | 16057408.26 | 49348009.96 | 3564039600.08 | 22206422412.26 |
| decision_days           | 2052.00 |        23.25 |   -10.00 |       4.00 |       13.00 |       27.00 |        161.00 |         548.00 |
| abs_margin              | 2052.00 |        16.15 |     0.01 |       7.33 |       15.07 |       22.89 |         45.02 |          86.41 |
| sen_copartisan          | 2039.00 |         1.09 |     0.00 |       0.00 |        1.00 |        2.00 |          3.00 |           4.00 |

All damage and aid measures are heavily right-skewed (NOAA damage mean $384M vs median $14.7M), so models use logs. 212 covered requests have $0 NOAA damage; 49% have no NOAA deaths.

## Correlations among political variables (main sample)

|                         |   swing |   gov_copartisan |   state_won_by_pres_party |   sen_copartisan |   sen_on_fema_committee |   pres_election_year |   abs_margin |
|:------------------------|--------:|-----------------:|--------------------------:|-----------------:|------------------------:|---------------------:|-------------:|
| swing                   |    1.00 |            -0.07 |                     -0.04 |            -0.05 |                   -0.08 |                 0.05 |        -0.53 |
| gov_copartisan          |   -0.07 |             1.00 |                      0.28 |             0.28 |                    0.03 |                -0.03 |         0.16 |
| state_won_by_pres_party |   -0.04 |             0.28 |                      1.00 |             0.61 |                   -0.06 |                 0.03 |         0.06 |
| sen_copartisan          |   -0.05 |             0.28 |                      0.61 |             1.00 |                   -0.04 |                -0.02 |         0.14 |
| sen_on_fema_committee   |   -0.08 |             0.03 |                     -0.06 |            -0.04 |                    1.00 |                -0.02 |         0.16 |
| pres_election_year      |    0.05 |            -0.03 |                      0.03 |            -0.02 |                   -0.02 |                 1.00 |        -0.04 |
| abs_margin              |   -0.53 |             0.16 |                      0.06 |             0.14 |                    0.16 |                -0.04 |         1.00 |

## Election years: approved DR declarations per year, 1980–2025 (COVID declarations excluded)

| pres_election_year   |   years |   mean_decl |   mean_ratio_to_trend |
|:---------------------|--------:|------------:|----------------------:|
| False                |   34.00 |       43.59 |                  0.96 |
| True                 |   12.00 |       47.92 |                  1.13 |

`mean_ratio_to_trend` divides each year's count by the average of the surrounding years (centred 5-year window excluding the year itself), so values above 1 mean more declarations than the local trend.