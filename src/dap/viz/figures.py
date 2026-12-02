"""Project figures. Run `python -m dap.viz.figures` to rebuild all of them."""

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

from dap.build import requests as rq
from dap.ingest import noaa_storms as ns
from dap.ingest import thresholds as th
from dap.viz import theme


def fig_threshold_real() -> list:
    """Statewide PA per-capita indicator, nominal vs constant 2025 dollars, FY1986 onward."""
    tw = th.threshold_wide()["statewide"].dropna()
    cpi = th.load_cpi()
    # Notices index to CPI for the 12 months ending August; the calendar year before the FY is close enough.
    real = tw * cpi[th.BASE_YEAR] / tw.index.to_series().sub(1).map(cpi)

    theme.apply()
    fig, ax = plt.subplots(figsize=(8, 4.6))
    blue, orange = theme.SERIES[0], theme.SERIES[1]
    ax.plot(real.index, real.values, color=blue, label="In 2025 dollars")
    ax.plot(tw.index, tw.values, color=orange, label="Nominal (as published)")
    for s, c in [(real, blue), (tw, orange)]:
        ax.plot(s.index[-1], s.iloc[-1], "o", ms=6, color=c, mec=theme.SURFACE, mew=2)
    ax.annotate(f"${real.iloc[0]:.2f}", (real.index[0], real.iloc[0]), xytext=(6, 0),
                textcoords="offset points", color=theme.TEXT, fontsize=9)
    ax.annotate(f"${real[2000]:.2f}", (2000, real[2000]), xytext=(0, -16),
                textcoords="offset points", ha="center", color=theme.TEXT, fontsize=9)
    ax.annotate(f"${tw.iloc[-1]:.2f}", (tw.index[-1], tw.iloc[-1]), xytext=(6, 2),
                textcoords="offset points", color=theme.TEXT, fontsize=9)
    ax.annotate(f"${real.iloc[-1]:.2f}", (real.index[-1], real.iloc[-1]), xytext=(6, -11),
                textcoords="offset points", color=theme.TEXT, fontsize=9)
    ax.axvspan(1985.5, 2000.5, color=theme.GRID, alpha=0.5, lw=0, zorder=0)
    ax.text(1990.5, 0.25, "Flat $1.00,\nnot indexed", ha="center", color=theme.TEXT_2, fontsize=9)
    ax.axvline(1996, color=theme.NEUTRAL, lw=1, ls=(0, (3, 3)))
    ax.text(1996.3, 0.25, "Main analysis\nwindow starts", color=theme.TEXT_2, fontsize=8.5)
    ax.set_ylim(0, 3.4)
    ax.set_xlim(1985, 2029)
    ax.yaxis.set_major_formatter(StrMethodFormatter("${x:.2f}"))
    ax.set_xlabel("Federal fiscal year")
    ax.legend(loc="upper right", ncols=2)
    theme.title(ax, "FEMA's damage bar lost a third of its real value by 2000, then held steady",
                "Statewide Public Assistance per-capita impact indicator, $ of damage per resident")
    theme.source(fig, "Source: FEMA notices in the Federal Register (44 CFR 206.48); "
                      "BLS CPI-U. Real values use the calendar year before each FY.")
    fig.subplots_adjust(bottom=0.16)
    return theme.save(fig, "ref_pc_threshold_real")


def fig_requests_per_year() -> list:
    """Major-disaster requests per calendar year of decision, approved vs denied, with the denial share."""
    p = pd.read_parquet(rq.OUT)
    p = p[(p.request_type == "major_disaster") & p.state_or_dc & ~p.tribal]
    y = p.decision_date.dt.year
    t = p.groupby([y, "outcome"]).size().unstack(fill_value=0).reindex(range(1953, 2027), fill_value=0)
    share = t.denied / (t.approved + t.denied)

    theme.apply()
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(10, 6.6), sharex=True,
                                  gridspec_kw={"height_ratios": [2.2, 1], "hspace": 0.12})
    blue, orange = theme.SERIES[0], theme.SERIES[1]
    kw = {"width": 0.8, "edgecolor": theme.SURFACE, "linewidth": 0.6}
    ax.bar(t.index, t.approved, color=blue, label="Approved", **kw)
    ax.bar(t.index, t.denied, bottom=t.approved, color=orange, label="Denied", **kw)
    for a in (ax, ax2):
        a.axvspan(1952.4, rq.DENIAL_RELIABLE_START - 0.5, color=theme.GRID, alpha=0.55, lw=0, zorder=0)
        a.axvline(1995.5, color=theme.NEUTRAL, lw=1, ls=(0, (3, 3)))
    ax.text(1966, 118, "Before 1980: request dates unusable,\nnot used for denial or timing analyses",
            ha="center", va="top", color=theme.TEXT_2, fontsize=8.5)
    ax2.text(1996.3, 66, "Main analysis window (NOAA damage for all hazards) \u2192", va="top",
             color=theme.TEXT_2, fontsize=8.5)
    for yr, lab in [(2011, "2011: record"), (2020, "2020: COVID-19")]:
        ax.text(yr, t.loc[yr].sum() + 1.5, lab, ha="center", va="bottom", color=theme.TEXT, fontsize=8.5)
    for a in (ax, ax2):
        a.set_axisbelow(True)
    ax.set_ylim(0, 120)
    ax.set_ylabel("Requests")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.80), ncols=1)
    theme.title(ax, "Major-disaster requests climbed after 1990 while denials stayed near 10–15 a year",
                "Governor requests for a major disaster declaration, 50 states + DC, by calendar year of decision")

    ax2.plot(share.index, share.values * 100, color=orange, lw=2)
    ax2.set_ylim(0, 70)
    ax2.set_yticks([0, 20, 40, 60])
    ax2.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    ax2.set_ylabel("Share denied")
    m80 = share.loc[1980:1995].mean() * 100
    m96 = share.loc[1996:2026].mean() * 100
    ax2.hlines(m80, 1979.5, 1995.5, color=theme.TEXT_2, lw=1)
    ax2.hlines(m96, 1995.5, 2026.5, color=theme.TEXT_2, lw=1)
    ax2.text(1987.5, 2, f"1980–95 avg {m80:.0f}%", ha="center", color=theme.TEXT, fontsize=8.5)
    ax2.text(2011, m96 + 14, f"1996–2026 avg {m96:.0f}%", ha="center", color=theme.TEXT, fontsize=8.5)
    ax2.set_xlim(1952, 2027.5)
    ax2.set_xlabel("Calendar year of decision")
    theme.source(fig, "Source: OpenFEMA Disaster Declarations Summaries v2 and Declaration Denials v1 "
                      "(refreshed 2026-11-18). Excludes tribal and territorial requests. 2026 is partial.")
    fig.subplots_adjust(bottom=0.11)
    return theme.save(fig, "p06_requests_per_year")


def fig_noaa_damage_by_year() -> list:
    """NOAA Storm Events damage per year (2025 $) and the share of events with damage recorded."""
    d = pd.read_parquet(ns.OUT, columns=["begin_date", "dmg_total_2025", "dmg_property"])
    y = d.begin_date.dt.year
    tot = d.groupby(y).dmg_total_2025.sum().div(1e9)
    pos = d.dmg_property.gt(0).groupby(y).mean().mul(100)

    theme.apply()
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True,
                                  gridspec_kw={"height_ratios": [2.2, 1], "hspace": 0.12})
    blue = theme.SERIES[0]
    ax.bar(tot.index, tot.values, width=0.8, color=blue, edgecolor=theme.SURFACE, linewidth=0.6)
    for a in (ax, ax2):
        a.set_axisbelow(True)
        a.axvspan(1979.4, 1995.5, color=theme.GRID, alpha=0.55, lw=0, zorder=0)
        a.axvline(1995.5, color=theme.NEUTRAL, lw=1, ls=(0, (3, 3)))
    ax.text(1987.5, 172, "1980–95: only hail, thunderstorm\nwind and tornado recorded", ha="center",
            va="top", color=theme.TEXT_2, fontsize=8.5)
    for yr, lab in [(2005, "2005: Katrina,\nRita, Wilma"), (2017, "2017: Harvey,\nIrma, Maria")]:
        ax.text(yr, tot[yr] + 2, lab, ha="center", va="bottom", color=theme.TEXT, fontsize=8.5)
    ax.annotate("Jan 2025 Los Angeles\nwildfires recorded at $0", (2025, tot[2025]), xytext=(2027.3, 92), ha="right",
                fontsize=8.5, color=theme.TEXT,
                arrowprops={"arrowstyle": "-", "color": theme.NEUTRAL, "lw": 0.8})
    ax.set_ylim(0, 195)
    ax.set_ylabel("Damage, $ bn (2025)")
    ax.yaxis.set_major_formatter(StrMethodFormatter("${x:.0f}"))
    theme.title(ax, "NOAA damage estimates miss some of the costliest recent disasters",
                "Property + crop damage in NOAA Storm Events, by year the event began, 2025 dollars")

    ax2.plot(pos.index, pos.values, color=blue, lw=2)
    ax2.set_ylim(0, 60)
    ax2.set_yticks([0, 20, 40, 60])
    ax2.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    ax2.set_ylabel("Events with\ndamage > $0")
    ax2.text(1996.3, 56, "1996 on: 48+ event types (floods, hurricanes, winter storms, fire\u2026)",
             va="top", color=theme.TEXT_2, fontsize=8.5)
    ax2.set_xlim(1979, 2027.5)
    ax2.set_xlabel("Year event began")
    theme.source(fig, "Source: NOAA NCEI Storm Events Database, details files 1980–2026 (newest revisions as of "
                      "2026-12-02); BLS CPI-U. 2026 is partial.")
    fig.subplots_adjust(bottom=0.11)
    return theme.save(fig, "p07_noaa_damage_by_year")


ALL = [fig_threshold_real, fig_requests_per_year, fig_noaa_damage_by_year]

if __name__ == "__main__":
    for f in ALL:
        for p in f():
            print(p)
