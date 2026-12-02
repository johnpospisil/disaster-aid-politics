"""Exploratory profile of the analysis table (P12).

Writes reports/eda/p12_profile.md and CSV tables in reports/tables/. Run with `python -m dap.eda`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from dap.build import politics as po

ROOT = Path(__file__).resolve().parents[2]
EDA = ROOT / "reports" / "eda"
TABLES = ROOT / "reports" / "tables"
ADMIN_ORDER = ["Carter", "Reagan", "Bush 41", "Clinton", "Bush 43", "Obama", "Trump I", "Biden", "Trump II"]
ADMIN_PARTY = {"Carter": "D", "Reagan": "R", "Bush 41": "R", "Clinton": "D", "Bush 43": "R", "Obama": "D",
               "Trump I": "R", "Biden": "D", "Trump II": "R"}


def load() -> pd.DataFrame:
    return pd.read_parquet(po.OUT)


def dr_states(d: pd.DataFrame, start: int = 1980) -> pd.DataFrame:
    return d[(d.request_year >= start) & (d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal]


def main_sample(d: pd.DataFrame) -> pd.DataFrame:
    return dr_states(d, 1996)


def wilson(k: pd.Series, n: pd.Series, z: float = 1.96) -> tuple[pd.Series, pd.Series]:
    p = k / n
    den = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return c - h, c + h


def by_admin(d: pd.DataFrame, start: int = 1980) -> pd.DataFrame:
    x = dr_states(d, start)
    g = x.groupby("admin").agg(requests=("approved", "size"), approved=("approved", "sum"))
    t = x[x.timing_valid].groupby("admin").decision_days
    g["approval_rate"] = g.approved / g.requests
    g["ci_lo"], g["ci_hi"] = wilson(g.approved, g.requests)
    g["days_p25"], g["days_median"], g["days_p75"], g["days_p90"] = (
        t.quantile(0.25), t.median(), t.quantile(0.75), t.quantile(0.9))
    g["days_median_approved"] = x[x.timing_valid & (x.approved == 1)].groupby("admin").decision_days.median()
    g["days_median_denied"] = x[x.timing_valid & (x.approved == 0)].groupby("admin").decision_days.median()
    g["party"] = g.index.map(ADMIN_PARTY)
    return g.reindex([a for a in ADMIN_ORDER if a in g.index])


def per_year(d: pd.DataFrame) -> pd.DataFrame:
    """Approved major-disaster declarations (states + DC, non-tribal) by calendar year of decision."""
    a = d[(d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal & (d.approved == 1)]
    y = a.decision_date.dt.year
    t = pd.DataFrame({"declarations": a.groupby(y).size(),
                      "covid": a[a.covid].groupby(y).size()}).fillna(0).astype(int)
    t = t.reindex(range(1980, 2027), fill_value=0)
    t["non_covid"] = t.declarations - t.covid
    t["pres_election_year"] = t.index % 4 == 0
    t["midterm_year"] = t.index % 4 == 2
    return t


def election_year_summary(t: pd.DataFrame, start: int = 1980, end: int = 2025) -> pd.DataFrame:
    x = t.loc[start:end].copy()
    # detrend: ratio to the centred 5-year mean of the other years (excludes the year itself)
    roll = x.non_covid.rolling(5, center=True, min_periods=3)
    x["trend_ex_self"] = (roll.sum() - x.non_covid) / (roll.count() - 1)
    x["ratio_to_trend"] = x.non_covid / x.trend_ex_self
    return x.groupby("pres_election_year").agg(years=("non_covid", "size"), mean_decl=("non_covid", "mean"),
                                               mean_ratio_to_trend=("ratio_to_trend", "mean"))


def profile(d: pd.DataFrame) -> str:
    w = main_sample(d)
    nr = w.isna().mean().sort_values(ascending=False)
    hz = w.groupby("hazard_group").agg(requests=("approved", "size"), approval=("approved", "mean"),
                                       median_ratio=("noaa_ratio_to_threshold", "median"),
                                       median_days=("decision_days", "median")).sort_values("requests", ascending=False)
    num = ["noaa_dmg_2025", "noaa_ratio_to_threshold", "noaa_deaths", "noaa_counties", "pa_fed_2025",
           "decision_days", "abs_margin", "sen_copartisan"]
    desc = w[num].describe(percentiles=[0.25, 0.5, 0.75, 0.99]).T
    pol = ["swing", "gov_copartisan", "state_won_by_pres_party", "sen_copartisan", "sen_on_fema_committee",
           "pres_election_year", "abs_margin"]
    corr = w[pol].astype(float).corr()
    adm = by_admin(d)
    t = per_year(d)
    ey = election_year_summary(t)
    for name, df in [("p12_by_admin", adm), ("p12_by_hazard", hz), ("p12_declarations_per_year", t),
                     ("p12_election_year_summary", ey), ("p12_political_corr", corr)]:
        df.to_csv(TABLES / f"{name}.csv")

    def md(df: pd.DataFrame, fmt: str = "{:,.2f}") -> str:
        return df.to_markdown(floatfmt=".2f") if hasattr(df, "to_markdown") else df.to_string()

    lines = [
        "# P12 data profile: requests_analysis.parquet",
        "",
        f"- Rows: {len(d):,} requests × {d.shape[1]} columns; key `request_number` unique: {d.request_number.is_unique}",
        f"- Main sample (DR, states + DC, non-tribal, requested 1996+): {len(w):,} requests, decided "
        f"{w.decision_date.min().date()} to {w.decision_date.max().date()}",
        f"- Requests per state in the main sample: min {w.state.value_counts().min()}, median "
        f"{w.state.value_counts().median():.0f}, max {w.state.value_counts().max()} "
        f"({', '.join(f'{k} {v}' for k, v in w.state.value_counts().head(5).items())})",
        "",
        "## Missing data (main sample, columns > 1% null)",
        "",
        md(nr[nr > 0.01].rename("null_rate").to_frame()),
        "",
        "Structural gaps: PA fields exist only for approved requests from 1998 on. `disaster_number` and the county "
        "counts exist only for approvals. NOAA fields are NaN for hazards NOAA does not cover (biological, other, earthquake).",
        "",
        "## Approval and decision time by administration (DR, states + DC, requested 1980+; raw, no controls)",
        "",
        md(adm[["party", "requests", "approval_rate", "ci_lo", "ci_hi", "days_median", "days_p90",
                "days_median_approved", "days_median_denied"]]),
        "",
        "## By hazard group (main sample)",
        "",
        md(hz),
        "",
        "## Numeric distributions (main sample)",
        "",
        md(desc[["count", "mean", "min", "25%", "50%", "75%", "99%", "max"]]),
        "",
        f"All damage and aid measures are heavily right-skewed (NOAA damage mean ${desc.loc['noaa_dmg_2025', 'mean'] / 1e6:,.0f}M "
        f"vs median ${desc.loc['noaa_dmg_2025', '50%'] / 1e6:,.1f}M), so models use logs. "
        f"{int((w.noaa_dmg_2025 == 0).sum())} covered requests have $0 NOAA damage; "
        f"{(w.noaa_deaths == 0).mean():.0%} have no NOAA deaths.",
        "",
        "## Correlations among political variables (main sample)",
        "",
        md(corr),
        "",
        "## Election years: approved DR declarations per year, 1980–2025 (COVID declarations excluded)",
        "",
        md(ey),
        "",
        "`mean_ratio_to_trend` divides each year's count by the average of the surrounding years (centred 5-year "
        "window excluding the year itself), so values above 1 mean more declarations than the local trend.",
    ]
    return "\n".join(lines)


def main() -> None:
    EDA.mkdir(parents=True, exist_ok=True)
    TABLES.mkdir(parents=True, exist_ok=True)
    text = profile(load())
    (EDA / "p12_profile.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
