"""Project figures. Run `python -m dap.viz.figures` to rebuild all of them."""

import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, StrMethodFormatter

from dap import eda
from dap.build import damage as dm
from dap.build import requests as rq
from dap.ingest import noaa_storms as ns
from dap.ingest import thresholds as th
from dap.models import approval as ap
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


def fig_damage_linkage() -> list:
    """(a) NOAA damage per capita relative to FEMA's threshold, approved vs denied;
    (b) NOAA damage vs FEMA PA federal obligations for approved requests."""
    d = pd.read_parquet(dm.OUT)
    w = d[(d.request_year >= 1996) & (d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal
          & d.noaa_hazard_covered]
    theme.apply()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.4), gridspec_kw={"wspace": 0.3})
    blue, orange = theme.SERIES[0], theme.SERIES[1]

    bins = np.linspace(-4, 4, 33)
    for val, lab, col in [(1, "Approved", blue), (0, "Denied", orange)]:
        r = w.loc[w.approved == val, "noaa_ratio_to_threshold"]
        n0 = int((r <= 0).sum())
        x = np.log10(r[r > 0])
        h, _ = np.histogram(x, bins=bins)
        share = h / len(r) * 100
        ax.step(bins[:-1], share, where="post", color=col, lw=2,
                label=f"{lab} (n={len(r):,}; {n0 / len(r):.0%} at $0)")
        med = np.log10(r[r > 0].median())
        ax.axvline(med, color=col, lw=1, ls=(0, (2, 2)))
    ax.axvline(0, color=theme.TEXT_2, lw=1)
    ax.text(-0.08, 15.6, "FEMA threshold \u2192", color=theme.TEXT_2, fontsize=8.5, ha="right")
    ax.set_xticks([-4, -2, 0, 2, 4], ["0.0001×", "0.01×", "1×", "100×", "10,000×"])
    ax.set_xlim(-4, 4.2)
    ax.set_ylim(0, 16.5)
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    ax.set_xlabel("NOAA damage per resident ÷ FEMA statewide indicator")
    ax.set_ylabel("Share of requests")
    ax.legend(loc="upper right", fontsize=8.5, bbox_to_anchor=(1.0, 0.93))
    theme.title(ax, "Damage separates approvals from denials",
                "Major-disaster requests, states + DC, 1996–2026; dashed = median")

    a = w[(w.approved == 1) & w.pa_fed_2025.notna() & (w.request_year >= 1999)]
    x = a.noaa_dmg_2025.clip(lower=1e5) / 1e9
    y = a.pa_fed_2025.clip(lower=1e5) / 1e9
    ax2.scatter(x, y, s=14, color=blue, alpha=0.45, edgecolor=theme.SURFACE, linewidth=0.4, clip_on=False)
    lim = [1e-4, 300]
    ax2.plot(lim, lim, color=theme.TEXT_2, lw=1)
    ax2.text(60, 105, "FEMA aid = NOAA damage", color=theme.TEXT_2, fontsize=8.5, rotation=45,
             ha="right", rotation_mode="anchor",
             path_effects=[pe.withStroke(linewidth=3, foreground=theme.SURFACE)])
    ax2.set_xscale("log")
    ax2.set_yscale("log")
    ax2.set_xlim(*lim)
    ax2.set_ylim(*lim)
    ticks = [1e-4, 1e-2, 1, 100]
    labs = ["$0.1M", "$10M", "$1B", "$100B"]
    ax2.set_xticks(ticks, labs)
    ax2.set_yticks(ticks, labs)
    ax2.grid(axis="x", color=theme.GRID, lw=0.8)
    ax2.minorticks_off()
    lab = {4856: "LA wildfires 2025", 4085: "Sandy, NY", 1603: "Katrina, LA", 4332: "Harvey, TX"}
    for dn, txt in lab.items():
        r = a[a.disaster_number == dn]
        if len(r):
            px, py = max(r.noaa_dmg_2025.iloc[0], 1e5) / 1e9, r.pa_fed_2025.iloc[0] / 1e9
            ax2.annotate(txt, (px, py), xytext=(6, -2), textcoords="offset points", fontsize=8.5,
                         color=theme.TEXT, path_effects=[pe.withStroke(linewidth=3, foreground=theme.SURFACE)])
    above = (a.pa_fed_2025 > a.noaa_dmg_2025.fillna(0)).mean()
    ax2.text(1.2e-4, 120, f"{above:.0%} of requests above the line:\nNOAA records less damage\nthan FEMA paid out",
             va="top", color=theme.TEXT, fontsize=8.5)
    ax2.set_xlabel("NOAA damage (property + crops), floored at $0.1M")
    ax2.set_ylabel("FEMA Public Assistance, federal share")
    theme.title(ax2, "NOAA often records less damage than FEMA pays",
                f"Approved major disasters, 1999–2026 (n={len(a):,}), 2025 $")
    theme.source(fig, "Sources: OpenFEMA declarations, denials and PA Funded Projects; NOAA Storm Events; Census "
                      "population; FEMA per-capita indicators (Federal Register). NOAA events matched by state, "
                      "date window ±3 days and hazard type.")
    fig.subplots_adjust(bottom=0.2)
    return theme.save(fig, "p09_damage_linkage")


def fig_declarations_election_years() -> list:
    """Chart 3: approved major-disaster declarations per year, presidential election years highlighted."""
    t = eda.per_year(eda.load())
    ey = eda.election_year_summary(t)
    theme.apply()
    fig, ax = plt.subplots(figsize=(10, 4.8))
    blue = theme.SERIES[0]
    other = "#c9c9c9"
    col = [blue if e else other for e in t.pres_election_year]
    kw = {"width": 0.8, "edgecolor": theme.SURFACE, "linewidth": 0.6}
    ax.bar(t.index, t.non_covid, color=col, **kw)
    ax.bar(t.index, t.covid, bottom=t.non_covid, color=col, hatch="////", alpha=0.45, **kw)
    ax.set_axisbelow(True)
    ax.text(2020, t.loc[2020].declarations + 1.5, "2020: incl. 57\nCOVID-19", ha="center", va="bottom",
            fontsize=8.5, color=theme.TEXT)
    ax.text(2026, t.loc[2026].declarations + 1.5, "partial", ha="center", va="bottom", fontsize=8, color=theme.TEXT_2)
    m_e, m_o = ey.loc[True, "mean_decl"], ey.loc[False, "mean_decl"]
    r_e, r_o = ey.loc[True, "mean_ratio_to_trend"], ey.loc[False, "mean_ratio_to_trend"]
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=blue, label=f"Presidential election year (avg {m_e:.0f}; {r_e:.2f}× local trend)"),
                       Patch(color=other, label=f"Other years (avg {m_o:.0f}; {r_o:.2f}× local trend)")],
              loc="upper left", fontsize=8.5)
    ax.set_xlim(1978.8, 2027.2)
    ax.set_ylim(0, 125)
    ax.set_ylabel("Approved declarations")
    pooled = pd.read_csv(ap.TABLES / "p13_approval_pooled_ame.csv", index_col=0).loc["pres_election_year"]
    d = eda.load()
    r = d[(d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal & ~d.covid.astype(bool)
          & d.request_date.notna()]
    rq = pd.DataFrame({"non_covid": r.groupby(r.request_date.dt.year).size()}).reindex(range(1980, 2027), fill_value=0)
    rq["pres_election_year"] = rq.index % 4 == 0
    req_ratio = eda.election_year_summary(rq).loc[True, "mean_ratio_to_trend"]
    theme.title(ax, "Election years bring slightly more declarations, but no higher odds of approval",
                "Major-disaster declarations approved per calendar year, 50 states + DC; hatched = COVID-19")
    theme.source(fig, theme.minus(
        "Source: OpenFEMA Disaster Declarations Summaries v2. Averages and trend ratios for 1980–2025, COVID "
        "declarations excluded;\nlocal trend = mean of the surrounding 4 years. 2026 is partial. With damage held "
        f"constant (P13 logit, 1996–2026), approval in election\nyears differs by {pooled.ame_pp:+.1f} pts (95% CI "
        f"{pooled.ci_lo_pp:+.1f} to {pooled.ci_hi_pp:+.1f}). Requests also run {req_ratio:.2f}× local trend in "
        "election years, so the extra declarations reflect more requests, not easier approval."))
    fig.subplots_adjust(bottom=0.2)
    return theme.save(fig, "chart3_declarations_election_years")


def fig_admin_comparison() -> list:
    """Chart 2 (draft): approval rate and decision time by administration, raw."""
    a = eda.by_admin(eda.load())
    theme.apply()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(11.5, 5.4), sharey=True, gridspec_kw={"wspace": 0.1})
    blue = theme.SERIES[0]
    y = np.arange(len(a))[::-1]
    labels = [f"{i} ({p})" for i, p in zip(a.index, a.party, strict=True)]
    ax.hlines(y, a.ci_lo * 100, a.ci_hi * 100, color=blue, lw=2, alpha=0.45)
    ax.plot(a.approval_rate * 100, y, "o", ms=8, color=blue, mec=theme.SURFACE, mew=2)
    for yi, (r, n) in zip(y, zip(a.approval_rate, a.requests, strict=True), strict=True):
        ax.text(r * 100, yi + 0.28, f"{r:.0%}", ha="center", fontsize=8.5, color=theme.TEXT)
        ax.text(101, yi, f"n={n}", va="center", fontsize=8, color=theme.TEXT_2)
    ax.set_yticks(y, labels)
    ax.set_xlim(30, 108)
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    ax.set_xlabel("Share of requests approved (95% CI)")
    ax.grid(axis="x", color=theme.GRID)
    ax.grid(axis="y", visible=False)
    theme.title(ax, "Approval rose for decades; decisions slowed",
                "Major-disaster requests, 50 states + DC, requested 1980–2026")

    ax2.hlines(y, a.days_p25, a.days_p75, color=blue, lw=6, alpha=0.3)
    ax2.plot(a.days_median, y, "o", ms=8, color=blue, mec=theme.SURFACE, mew=2)
    for yi, (m, p90) in zip(y, zip(a.days_median, a.days_p90, strict=True), strict=True):
        ax2.text(m, yi + 0.28, f"{m:.0f}", ha="center", fontsize=8.5, color=theme.TEXT)
        ax2.plot(p90, yi, "|", ms=10, color=theme.TEXT_2)
    ax2.set_xlim(0, 160)
    ax2.set_xlabel("Days to decision: median (dot), middle 50% (bar), 90th pct (tick)")
    ax2.grid(axis="x", color=theme.GRID)
    ax2.grid(axis="y", visible=False)
    ax2.text(158, y[0] + 0.1, "Trump II: decisions through Nov 2026.\nRequests still pending are not in\nFEMA's data, so recent waits are\nunderstated.",
             ha="right", va="top", fontsize=8, color=theme.TEXT_2)
    theme.source(fig, "Source: OpenFEMA Disaster Declarations Summaries v2 and Declaration Denials v1. Raw rates with no "
                      "damage controls; damage-adjusted comparisons come in P13. Administration = president on the "
                      "decision date. Timing uses requests with valid request dates.")
    fig.subplots_adjust(bottom=0.17, left=0.13, right=0.97)
    return theme.save(fig, "chart2_admin_comparison_draft")


def fig_approval_ame() -> list:
    """P13: average marginal effects of political variables on approval, pooled and by administration."""
    res = ap.run()
    pooled, by = res["pooled"], res["by_admin"]
    vars_ = ap.POLITICAL
    rows = ["Pooled"] + ap.ADMINS
    theme.apply()
    fig, axes = plt.subplots(1, len(vars_), figsize=(13, 5.2), sharey=True, gridspec_kw={"wspace": 0.12})
    blue = theme.SERIES[0]
    y = np.arange(len(rows))[::-1]
    for ax, v in zip(axes, vars_, strict=True):
        for yi, r in zip(y, rows, strict=True):
            t = pooled.loc[v] if r == "Pooled" else by[(by.admin == r) & (by.index == v)]
            if r != "Pooled":
                if t.empty:
                    ax.text(0, yi, "n/a", ha="center", va="center", fontsize=8, color=theme.TEXT_2)
                    continue
                t = t.iloc[0]
            col = theme.TEXT if r == "Pooled" else blue
            ax.hlines(yi, t.ci_lo_pp, t.ci_hi_pp, color=col, lw=2, alpha=0.5)
            ax.plot(t.ame_pp, yi, "o", ms=7 if r == "Pooled" else 6, color=col, mec=theme.SURFACE, mew=1.5)
        ax.axvline(0, color=theme.TEXT_2, lw=1)
        ax.axhline(y[0] - 0.5, color=theme.GRID, lw=1)
        ax.set_xlim(-60, 60)
        ax.set_xticks([-40, -20, 0, 20, 40])
        ax.grid(axis="x", color=theme.GRID)
        ax.grid(axis="y", visible=False)
        ax.set_title(ap.LABELS[v].replace(" (margin < 5 pts)", "\n(margin < 5 pts)").replace(
            "Governor in president's party", "Governor in\npresident's party").replace(
            "State voted for president's party", "State voted for\npresident's party").replace(
            "Senator on a FEMA committee", "Senator on a\nFEMA committee").replace(
            "Presidential election year", "Presidential\nelection year"), fontsize=10, loc="center", pad=6)
    n = by.groupby("admin").n.first()
    axes[0].set_yticks(y, [f"Pooled (n={pooled.attrs['n']:,})"] + [f"{a} (n={n[a]})" for a in ap.ADMINS])
    fig.supxlabel("Change in probability of approval, percentage points (95% CI, clustered by state)",
                  fontsize=10, color=theme.TEXT_2, y=0.1)
    fig.suptitle("With damage held constant, only a governor in the president's party shows a (small, borderline) link to approval",
                 x=0.06, ha="left", fontsize=13, fontweight="bold", y=0.99)
    fig.text(0.06, 0.915, "Average marginal effects from logit models of major-disaster approval, 1996–2026. Pooled: "
             "state, hazard and administration fixed effects; by administration: FEMA-region and hazard fixed effects",
             fontsize=9.5, color=theme.TEXT_2)
    theme.source(fig, "Controls: NOAA damage per capita relative to FEMA's indicator, $0-damage flag, deaths, counties hit. "
                      "4 of 29 administration-level estimates have p < 0.05 (1.5 expected by chance); none survive "
                      "Holm or Benjamini–Hochberg correction. Associations, not causal effects.")
    fig.subplots_adjust(left=0.13, right=0.98, top=0.78, bottom=0.2)
    return theme.save(fig, "p13_approval_ame")


def fig_hero_approval_curves() -> list:
    """P14 (hero v1): predicted approval vs damage for swing / non-swing states and co-partisan governors."""
    w = ap.sample()
    m, used, _ = ap.fit_logit(w, ["state", "hazard_group", "admin"])
    ratios = np.r_[0, np.geomspace(0.01, 300, 60)]
    edges = np.array([0, 1e-9, 0.1, 0.3, 1, 3, 10, 30, 100, np.inf])
    panels = [("swing", "Swing state (previous presidential margin < 5 pts)", "Not swing", "Swing"),
              ("gov_copartisan", "Governor in the president's party", "Other party / independent", "Same party")]
    curves = pd.concat([ap.predicted_curves(m, used, v, ratios) for v, *_ in panels])
    obs = pd.concat([ap.observed_bins(used, v, edges) for v, *_ in panels])
    curves.to_csv(ap.TABLES / "p14_hero_curves.csv", index=False)
    obs.to_csv(ap.TABLES / "p14_hero_observed_bins.csv", index=False)
    pooled = ap.ame_table(m, ap.POLITICAL)

    theme.apply()
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.6), sharey=True, gridspec_kw={"wspace": 0.08})
    cols = {0: theme.SERIES[0], 1: theme.SERIES[1]}
    halo = [pe.withStroke(linewidth=3, foreground=theme.SURFACE)]
    for ax, (v, ttl, lab0, lab1) in zip(axes, panels, strict=True):
        c = curves[curves["var"] == v]
        o = obs[obs["var"] == v]
        for g, lab in ((0, lab0), (1, lab1)):
            cg = c[(c.group == g) & (c.ratio > 0)]
            ax.fill_between(cg.ratio, cg.lo * 100, cg.hi * 100, color=cols[g], alpha=0.15, lw=0)
            ax.plot(cg.ratio, cg.p * 100, color=cols[g], lw=2, label=lab)
            z = c[(c.group == g) & (c.ratio == 0)].iloc[0]
            xz = 0.0035 * (1.35 if g else 1 / 1.35)
            ax.vlines(xz, z.lo * 100, z.hi * 100, color=cols[g], lw=2, alpha=0.5)
            ax.plot(xz, z.p * 100, "o", color=cols[g], ms=7, mec=theme.SURFACE, mew=1.5)
            og = o[(o.group == g) & (o.n >= 10) & (o.ratio > 0)]
            ax.scatter(og.ratio, og.rate * 100, s=og.n.clip(upper=300) / 3 + 10, facecolor="none",
                       edgecolor=cols[g], lw=1, alpha=0.8, zorder=3)
        ax.set_xscale("log")
        ax.set_xlim(0.002, 400)
        ax.set_ylim(40, 101)
        ax.axvline(1, color=theme.TEXT_2, lw=1, ls=(0, (3, 3)))
        ax.text(1.1, 42, "damage = FEMA\nper-capita indicator", fontsize=8, color=theme.TEXT_2, va="bottom")
        ax.axvline(0.0075, color=theme.GRID, lw=1)
        ax.set_xticks([0.0035, 0.01, 0.1, 1, 10, 100], ["NOAA\n$0", "0.01×", "0.1×", "1×", "10×", "100×"])
        ax.grid(axis="x", visible=False)
        ame = pooled.loc[v]
        ax.set_title(ttl, fontsize=11, loc="left", pad=8)
        short = {"swing": "swing − not swing", "gov_copartisan": "same party − other"}[v]
        ax.text(0.02, 0.97, theme.minus(f"Average gap, {short}:\n{ame.ame_pp:+.1f} pts "
                                        f"(95% CI {ame.ci_lo_pp:+.1f} to {ame.ci_hi_pp:+.1f})"),
                transform=ax.transAxes, fontsize=9, color=theme.TEXT, va="top", path_effects=halo)
        ax.legend(loc="lower right", bbox_to_anchor=(1.0, 0.16), fontsize=9, handlelength=1.5)
        ax.set_xlabel("NOAA damage per capita ÷ FEMA statewide per-capita indicator (log scale)", fontsize=9)
    axes[0].yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    axes[0].set_ylabel("Predicted probability of approval")
    fig.suptitle("Damage moves approval far more than either political variable; the political gaps are a few points",
                 x=0.06, ha="left", fontsize=13, fontweight="bold", y=1.0)
    fig.text(0.06, 0.925, "Predicted approval of major-disaster requests, 1996–2026, from a logit with state, hazard "
             "and administration fixed effects (lines, 95% bands); circles are raw approval rates by damage bin "
             "(size = requests)", fontsize=9.5, color=theme.TEXT_2)
    sc_path = ap.TABLES / "p19_spec_curve.csv"
    robust = ""
    if sc_path.exists():
        sc = pd.read_csv(sc_path)
        g = sc[(sc.model == "approval") & (sc.term == "gov_copartisan")]
        sw = sc[(sc.model == "approval") & (sc.term == "swing")]
        robust = theme.minus(f" Across {len(g)} robustness specifications (chart 6) the co-partisan gap ranges "
                             f"{g.est.min():+.1f} to {g.est.max():+.1f} pts; the swing gap has p < 0.05 in "
                             f"{int((sw.p < 0.05).sum())} of {len(sw)}.")
    theme.source(fig, f"Predictions average over all {int(m.nobs):,} modelled requests with the political variable set "
                      "to each value. Bands: 1,000 draws from the state-clustered covariance.\n" + robust.strip() +
                      "\nSources: OpenFEMA, NOAA Storm Events, Census, MEDSL, CSPP/Wikidata. Associations, not causal "
                      "effects.")
    fig.subplots_adjust(left=0.07, right=0.98, top=0.82, bottom=0.22)
    return theme.save(fig, "hero_approval_curves")


def fig_aid_ppml() -> list:
    """P15: political associations with PA dollars (PPML), pooled variants and by administration."""
    from dap.models import aid_ppml as pp
    res = pp.run()
    by = res["by_admin"]
    vars_ = pp.POLITICAL
    pooled_rows = [("Pooled PPML", res["pooled"], res["pooled"].attrs["n"]),
                   (f"…without {pp.TRIM_TOP} largest", res["trim"], int(res["trim"].n.iloc[0])),
                   ("…equal weight (log OLS)", res["log_ols"], int(res["log_ols"].n.iloc[0]))]
    rows = [r[0] for r in pooled_rows] + ap.ADMINS
    lo_x, hi_x = 0.25, 4
    theme.apply()
    fig, axes = plt.subplots(1, len(vars_), figsize=(13, 6), sharey=True, gridspec_kw={"wspace": 0.12})
    y = np.arange(len(rows))[::-1].astype(float)
    y[len(pooled_rows):] -= 0.5
    for ax, v in zip(axes, vars_, strict=True):
        for yi, r in zip(y, rows, strict=True):
            if r in ap.ADMINS:
                t = by[(by.admin == r) & (by.index == v)]
                if t.empty:
                    ax.text(1, yi, "n/a", ha="center", va="center", fontsize=8, color=theme.TEXT_2)
                    continue
                t, col, ms = t.iloc[0], theme.SERIES[0], 6
            else:
                t = next(x[1] for x in pooled_rows if x[0] == r).loc[v]
                col, ms = theme.TEXT, 7 if r == "Pooled PPML" else 6
            lo, hi, pt = 1 + t.pct_lo / 100, 1 + t.pct_hi / 100, 1 + t.pct / 100
            ax.hlines(yi, max(lo, lo_x), min(hi, hi_x), color=col, lw=2, alpha=0.5)
            for edge, cond, mk in ((lo_x, lo < lo_x, "<"), (hi_x, hi > hi_x, ">")):
                if cond:
                    ax.plot(edge, yi, mk, color=col, ms=5, alpha=0.7, clip_on=False)
            if lo_x <= pt <= hi_x:
                hollow = r == "…equal weight (log OLS)"
                ax.plot(pt, yi, "o", ms=ms, color=col, mec=col if hollow else theme.SURFACE, mew=1.5,
                        mfc=theme.SURFACE if hollow else col)
        ax.set_xscale("log")
        ax.set_xlim(lo_x, hi_x)
        ax.set_xticks([0.5, 1, 2], ["−50%", "0", "+100%"])
        ax.minorticks_off()
        ax.axvline(1, color=theme.TEXT_2, lw=1)
        ax.axhline(y[len(pooled_rows) - 1] - 0.75, color=theme.GRID, lw=1)
        ax.grid(axis="x", color=theme.GRID)
        ax.grid(axis="y", visible=False)
        ax.set_title(ap.LABELS[v].replace(" (margin < 5 pts)", "\n(margin < 5 pts)").replace(
            "Governor in president's party", "Governor in\npresident's party").replace(
            "State voted for president's party", "State voted for\npresident's party").replace(
            "Senator on a FEMA committee", "Senator on a\nFEMA committee").replace(
            "Presidential election year", "Presidential\nelection year"), fontsize=10, loc="center", pad=6)
    n = by.groupby("admin").n.first()
    axes[0].set_yticks(y, [f"{r} (n={k:,})" for r, _, k in pooled_rows] + [f"{a} (n={n[a]})" for a in ap.ADMINS])
    fig.supxlabel("Difference in expected PA dollars, % (95% CI, clustered by state; log scale)",
                  fontsize=10, color=theme.TEXT_2, y=0.1)
    fig.suptitle("The political gaps in aid dollars rest on a handful of catastrophes",
                 x=0.06, ha="left", fontsize=13, fontweight="bold", y=0.99)
    fig.text(0.06, 0.915, "PPML of federal Public Assistance obligations (2025 $) for approved major disasters, "
             "requested 1999–2026. Pooled: state, hazard and administration fixed effects; "
             "by administration: FEMA-region and hazard fixed effects", fontsize=9.5, color=theme.TEXT_2)
    fr = res["fragility"]
    survivors = "; ".join(f"{r.admin}, {r.label.lower()}" for r in fr.itertuples())
    ks = f"{int(fr.k_to_lose_significance.min())}–{int(fr.k_to_lose_significance.max())}"
    theme.source(fig, "Controls: log NOAA damage, $0-damage flag, deaths, counties hit, state population. PPML weights "
                      "declarations by dollars, and the largest 1% hold half of all PA; hollow dots weight each "
                      f"declaration equally.\n{len(fr)} of 29 administration estimates survive Benjamini–Hochberg "
                      f"correction ({survivors});\neach loses significance when that administration's {ks} largest "
                      "events are dropped. Associations, not causal effects.")
    fig.subplots_adjust(left=0.16, right=0.98, top=0.8, bottom=0.22)
    return theme.save(fig, "p15_aid_ppml")


def fig_chart2_admin() -> list:
    """Chart 2 (P17): approval rates (raw and damage-adjusted) and time to decision by administration."""
    from dap.models import timing as tm
    a = eda.by_admin(eda.load())
    w = ap.sample()
    m, used, _ = ap.fit_logit(w, ["state", "hazard_group", "admin"])
    adj = ap.adjusted_by_admin(m, used)
    adj.to_csv(ap.TABLES / "p13_adjusted_approval.csv")
    e = tm.episodes()
    km = tm.km_table(e, "admin", tm.ADMIN_ORDER)
    cut, hz = e.attrs["cut"], e.attrs["horizon"]
    order = [x for x in tm.ADMIN_ORDER if x in a.index]
    theme.apply()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 5.8), sharey=True, gridspec_kw={"wspace": 0.08})
    blue, ink = theme.SERIES[0], theme.TEXT
    y = np.arange(len(order))[::-1].astype(float)
    ypos = dict(zip(order, y, strict=True))
    for adm in order:
        r, yi = a.loc[adm], ypos[adm]
        ax.hlines(yi + 0.14, r.ci_lo * 100, r.ci_hi * 100, color=theme.NEUTRAL, lw=2, alpha=0.6)
        ax.plot(r.approval_rate * 100, yi + 0.14, "o", ms=7, color=theme.NEUTRAL, mec=theme.SURFACE, mew=1.5)
        if adm in adj.index:
            q = adj.loc[adm]
            ax.hlines(yi - 0.14, q.lo * 100, q.hi * 100, color=blue, lw=2.5)
            ax.plot(q.p * 100, yi - 0.14, "o", ms=8, color=blue, mec=theme.SURFACE, mew=1.5)
            ax.text(q.hi * 100 + 1, yi - 0.14, f"{q.p:.0%}", va="center", fontsize=8.5, color=ink)
        else:
            ax.text(r.ci_hi * 100 + 1, yi + 0.14, f"{r.approval_rate:.0%}", va="center", fontsize=8.5,
                    color=theme.TEXT_2)
    yc, rc, qc = ypos["Clinton"], a.loc["Clinton"], adj.loc["Clinton"]
    ax.text(rc.ci_lo * 100 - 1.5, yc + 0.14, "raw share approved (all years)", ha="right", va="center",
            fontsize=8.5, color=theme.TEXT_2)
    ax.text(qc.lo * 100 - 1.5, yc - 0.14, "damage-adjusted (1996–2026 requests)", ha="right", va="center",
            fontsize=8.5, color=ink)
    ax.set_yticks(y, [f"{x} ({eda.ADMIN_PARTY[x]})" for x in order])
    ax.set_xlim(30, 102)
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    ax.set_xlabel("Major-disaster requests approved (95% CI)")
    ax.grid(axis="x", color=theme.GRID)
    ax.grid(axis="y", visible=False)
    ax.axhline(ypos["Clinton"] + 0.5, color=theme.GRID, lw=1)
    theme.title(ax, "Adjusted approval held at 84–88% until 2025, then 77%; median waits grew from 7 to 50 days",
                "Major-disaster requests, 50 states + DC, by administration")

    for adm in order:
        r, yi = km.loc[adm], ypos[adm]
        hi = min(r.median_hi, 100)
        ax2.hlines(yi, r.median_lo, hi, color=blue, lw=2.5)
        ax2.plot(r.median_days, yi, "o", ms=8, color=blue, mec=theme.SURFACE, mew=1.5)
        ax2.text(hi + 2, yi, f"{r.median_days:.0f} days", va="center", fontsize=8.5, color=ink)
        ax2.text(97, yi, f"{r.decided_30d:.0%}", va="center", ha="right", fontsize=8.5, color=theme.TEXT_2)
    ax2.text(97, y[0] + 0.62, "Decided in\n30 days", ha="right", va="bottom", fontsize=8, color=theme.TEXT_2)
    ax2.set_xlim(0, 100)
    ax2.set_xlabel("Median days from request to decision (Kaplan–Meier, 95% CI)")
    ax2.grid(axis="x", color=theme.GRID)
    ax2.grid(axis="y", visible=False)
    ax2.axhline(ypos["Clinton"] + 0.5, color=theme.GRID, lw=1)
    theme.source(fig, "Source: OpenFEMA Declarations Summaries v2 and Declaration Denials v1. Approval: administration "
                      "on the decision date; adjusted = average predicted approval from the P13 logit (NOAA damage, "
                      "deaths, counties, hazard, state)\nif every 1996–2026 request had been decided under that "
                      "administration. Timing: requests made 1980 to "
                      f"{cut - pd.Timedelta(days=hz):%b %Y} ({hz} days before the {cut:%-d %b %Y} data cut), "
                      "attributed to the president in office while each request waited.\nRequests still pending are "
                      "not in FEMA's data, so the most recent waits may be understated. Associations only.")
    fig.subplots_adjust(bottom=0.2, left=0.11, right=0.98)
    return theme.save(fig, "chart2_admin_comparison")


def fig_timing_cif() -> list:
    """P17: cumulative incidence of approval and denial by days since request, one panel per administration."""
    from dap.models import timing as tm
    e = tm.episodes()
    cif = tm.cif_curves(e)
    km = tm.km_table(e, "admin", tm.ADMIN_ORDER)
    hz = e.attrs["horizon"]
    theme.apply()
    fig, axes = plt.subplots(3, 3, figsize=(11, 8.2), sharex=True, sharey=True,
                             gridspec_kw={"hspace": 0.35, "wspace": 0.08})
    blue, orange = theme.SERIES[0], theme.SERIES[1]
    for ax, adm in zip(axes.flat, tm.ADMIN_ORDER, strict=True):
        c = cif[cif.group == adm]
        ax.plot(c.day, c.approved * 100, color=blue)
        ax.plot(c.day, c.denied * 100, color=orange)
        r = km.loc[adm]
        ax.axvline(r.median_days, color=theme.TEXT_2, lw=1, ls=(0, (3, 3)))
        ax.text(hz - 2, c.approved.iloc[-1] * 100 - 4, f"{c.approved.iloc[-1]:.0%}", ha="right", va="top",
                fontsize=8, color=theme.TEXT)
        ax.text(hz - 2, c.denied.iloc[-1] * 100 + 4, f"{c.denied.iloc[-1]:.0%}", ha="right", va="bottom",
                fontsize=8, color=theme.TEXT)
        ax.set_title(f"{adm} ({eda.ADMIN_PARTY[adm]}), n={int(r.requests)}", fontsize=10, loc="left", pad=14)
        ax.text(0, 1.015, f"half decided by day {r.median_days:.0f} (dashed line)", transform=ax.transAxes,
                fontsize=8, color=theme.TEXT_2, va="bottom")
        ax.set_xlim(0, hz)
        ax.set_ylim(0, 100)
        ax.set_xticks([0, 30, 60, 90, 120, 150, 180])
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    from matplotlib.lines import Line2D
    fig.legend([Line2D([], [], color=blue), Line2D([], [], color=orange)], ["Approved", "Denied"],
               loc="upper right", ncol=2, bbox_to_anchor=(0.98, 0.955), fontsize=9)
    fig.supxlabel("Days since the state's request", fontsize=10, color=theme.TEXT_2, y=0.065)
    fig.supylabel("Share of requests decided", fontsize=10, color=theme.TEXT_2, x=0.02)
    fig.suptitle("Decisions have arrived later under each recent administration",
                 x=0.06, ha="left", fontsize=13, fontweight="bold", y=0.995)
    fig.text(0.06, 0.95, f"Cumulative share of major-disaster requests approved or denied within {hz} days "
             "(Aalen–Johansen, approval and denial as competing outcomes)", fontsize=9.5, color=theme.TEXT_2)
    theme.source(fig, "Source: OpenFEMA. 50 states + DC, requests 1980 to "
                      f"{e.attrs['cut'] - pd.Timedelta(days=hz):%b %Y}; a request's waiting time is attributed to the "
                      "president in office while it waited. No damage controls.\nRequests still pending at the data "
                      "cut are not in FEMA's data. Carter covers requests from 1980 only.")
    fig.subplots_adjust(top=0.89, bottom=0.12)
    return theme.save(fig, "p17_timing_cif")


def fig_timing_hr() -> list:
    """P17: hazard ratios of political variables for time to any decision, pooled and by administration."""
    from dap.models import timing as tm
    res = tm.run()
    by = res["cox_by_admin"]
    by = by[by.outcome == "decision"]
    vars_ = tm.POLITICAL
    pooled_rows = [("Pooled Cox", res["cox_pooled"][res["cox_pooled"].outcome == "decision"]),
                   ("…without 2020 requests", res["cox_no2020"])]
    rows = [r[0] for r in pooled_rows] + ap.ADMINS
    lo_x, hi_x = 0.25, 4
    theme.apply()
    fig, axes = plt.subplots(1, len(vars_), figsize=(13, 5.6), sharey=True, gridspec_kw={"wspace": 0.12})
    y = np.arange(len(rows))[::-1].astype(float)
    y[len(pooled_rows):] -= 0.5
    for ax, v in zip(axes, vars_, strict=True):
        for yi, r in zip(y, rows, strict=True):
            if r in ap.ADMINS:
                t = by[(by.admin == r) & (by.index == v)]
                if t.empty:
                    ax.text(1, yi, "too few", ha="center", va="center", fontsize=8, color=theme.TEXT_2)
                    continue
                t, col = t.iloc[0], theme.SERIES[0]
            else:
                t, col = next(x[1] for x in pooled_rows if x[0] == r).loc[v], theme.TEXT
            ax.hlines(yi, max(t.hr_lo, lo_x), min(t.hr_hi, hi_x), color=col, lw=2, alpha=0.5)
            for edge, cond, mk in ((lo_x, t.hr_lo < lo_x, "<"), (hi_x, t.hr_hi > hi_x, ">")):
                if cond:
                    ax.plot(edge, yi, mk, color=col, ms=5, alpha=0.7, clip_on=False)
            ax.plot(t.hr, yi, "o", ms=6.5, color=col, mec=theme.SURFACE, mew=1.5)
        ax.set_xscale("log")
        ax.set_xlim(lo_x, hi_x)
        ax.set_xticks([0.5, 1, 2], ["0.5×\nslower", "1", "2×\nsooner"])
        ax.minorticks_off()
        ax.axvline(1, color=theme.TEXT_2, lw=1)
        ax.axhline(y[len(pooled_rows) - 1] - 0.75, color=theme.GRID, lw=1)
        ax.grid(axis="x", color=theme.GRID)
        ax.grid(axis="y", visible=False)
        ax.set_title(tm.LABELS[v].replace(" (margin < 5 pts)", "\n(margin < 5 pts)").replace(
            "Governor in president's party", "Governor in\npresident's party").replace(
            "State voted for president's party", "State voted for\npresident's party").replace(
            "Senator on a FEMA committee", "Senator on a\nFEMA committee").replace(
            "Requested in a presidential election year", "Requested in a\npresidential election year"),
            fontsize=10, loc="center", pad=6)
    n = by.groupby("admin").n.first()
    pa = res["cox_pooled"].attrs
    axes[0].set_yticks(y, [f"Pooled Cox (n={pa['n_requests']:,})",
                           f"…without 2020 (n={int(res['cox_no2020'].n.iloc[0]):,})"]
                       + [f"{a} (n={n[a]})" for a in ap.ADMINS])
    fig.supxlabel("Hazard ratio for reaching a decision (95% CI, clustered by state; log scale)",
                  fontsize=10, color=theme.TEXT_2, y=0.1)
    fig.suptitle("No political variable consistently speeds up or slows down decisions",
                 x=0.06, ha="left", fontsize=13, fontweight="bold", y=0.99)
    fig.text(0.06, 0.875, f"Cox models of days to any decision, major-disaster requests 1996–2026 "
             f"(censored at {tm.HORIZON} days).\nControls: NOAA damage ÷ threshold, $0 flag, deaths, counties; "
             "hazard strata; region (and pooled: administration) indicators", fontsize=9.5, color=theme.TEXT_2)
    b = by[by.index.isin(vars_)]
    sig = b[b.p < 0.05]
    surv = b[b.p_holm < 0.05]
    theme.source(fig, f"{len(sig)} of {len(b)} administration estimates have p < 0.05 (~{0.05 * len(b):.1f} expected "
                      f"by chance); {len(surv)} survive{'s' if len(surv) == 1 else ''} Holm correction"
                      + (" (" + "; ".join(f"{r.admin}, {r.label.lower()}" for r in surv.itertuples()) + ")"
                         if len(surv) else "")
                      + ". Signs differ across administrations.\n“Too few”: fewer than 10 requests in one group. "
                      "Trump II covers requests to Apr 2026; pending requests are not in FEMA's data. "
                      "Associations, not causal effects.")
    fig.subplots_adjust(left=0.16, right=0.98, top=0.77, bottom=0.22)
    return theme.save(fig, "p17_timing_hr")


def fig_rd_chart5() -> list:
    """Chart 5 (P18): approval around FEMA's per-capita indicator (proxy RD on NOAA damage)."""
    from dap.models import threshold_rd as rdm
    w = rdm.sample()
    main = rdm.rd(w)
    dn = rdm.density_test(w)
    h = main["h"]
    b = rdm.bins(w, width=0.5, lim=6)
    theme.apply()
    fig, (ax, axh) = plt.subplots(2, 1, figsize=(10, 7.2), sharex=True,
                                  gridspec_kw={"height_ratios": [3, 1], "hspace": 0.08})
    blue = theme.SERIES[0]
    for side, grid in (("left", np.linspace(-h, -1e-6, 60)), ("right", np.linspace(0, h, 60))):
        c = rdm.fit_curve(w, h, side, grid)
        ax.fill_between(c.r, c.lo * 100, c.hi * 100, color=blue, alpha=0.15, lw=0)
        ax.plot(c.r, c.fit * 100, color=blue, lw=2.5)
    inside = b.mid.abs() <= h
    ax.plot(b.r[inside], b.rate[inside] * 100, "o", ms=7, color=theme.TEXT, mec=theme.SURFACE, mew=1.5)
    ax.plot(b.r[~inside], b.rate[~inside] * 100, "o", ms=6, color=theme.NEUTRAL, mec=theme.SURFACE, mew=1.5)
    ax.axvline(0, color=theme.TEXT_2, lw=1, ls=(0, (4, 3)))
    for a_ in (ax, axh):
        a_.axvspan(-h, h, color=theme.GRID, alpha=0.35, lw=0, zorder=0)
    ax.text(0.08, 52, "FEMA statewide\nper-capita indicator (1×)", fontsize=8.5, color=theme.TEXT_2, va="bottom")
    left = rdm.fit_curve(w, h, "left", np.array([-1e-6])).fit.iloc[0] * 100
    right = rdm.fit_curve(w, h, "right", np.array([0.0])).fit.iloc[0] * 100
    ax.annotate("", xy=(0.02, right), xytext=(0.02, left),
                arrowprops={"arrowstyle": "->", "color": theme.TEXT, "lw": 1.2})
    ax.text(-0.12, 61, theme.minus(f"jump {main['coef'] * 100:+.1f} pts\nrobust 95% CI\n"
                                   f"{main['rb_lo'] * 100:+.1f} to {main['rb_hi'] * 100:+.1f}"), ha="right", va="center", fontsize=9,
            color=theme.TEXT)
    ax.text(-h + 0.08, 51, f"shaded: bandwidth\nused for the fit\n({np.exp(-h):.2f}× to {np.exp(h):.1f}×)",
            fontsize=8, color=theme.TEXT_2, va="bottom")
    ax.set_ylim(50, 105)
    ax.set_yticks([50, 60, 70, 80, 90, 100])
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
    ax.set_ylabel("Requests approved")
    theme.title(ax, "Approval appears to step up where NOAA damage crosses FEMA's per-capita indicator",
                "Major-disaster requests 1996–2026 by NOAA damage per capita ÷ FEMA's statewide indicator; "
                "dots = binned approval rates")
    axh.bar(b.mid, b.n, width=0.46, color=theme.NEUTRAL, alpha=0.7)
    axh.axvline(0, color=theme.TEXT_2, lw=1, ls=(0, (4, 3)))
    axh.text(-5.8, b.n.max() * 0.95, f"No bunching at the line\n(density test p = {dn['p']:.2f})", fontsize=8.5,
             color=theme.TEXT_2, va="top")
    axh.set_ylabel("Requests")
    ticks = [0.01, 0.1, 1, 10, 100]
    axh.set_xticks(np.log(ticks), ["0.01×", "0.1×", "1×", "10×", "100×"])
    axh.set_xlim(-6, 6)
    axh.set_xlabel("NOAA damage per capita ÷ FEMA statewide indicator (log scale)")
    theme.source(fig, "Source: OpenFEMA, NOAA Storm Events, Census, Federal Register. rdrobust local-linear RD, "
                      "triangular kernel, MSE-optimal bandwidth, SEs clustered by state; "
                      f"n = {len(w):,}\n(requests with NOAA $0 excluded). FEMA applies the indicator to its own "
                      "damage assessment, not NOAA's, so NOAA is a noisy proxy for the line FEMA uses.\n"
                      "The jump is not robust to halving the bandwidth or dropping requests nearest the line. "
                      "Associations only.")
    fig.subplots_adjust(bottom=0.16)
    return theme.save(fig, "chart5_threshold_rd")


def fig_rd_checks() -> list:
    """P18: RD robustness: sensitivity and placebo cutoffs, covariate balance, political gaps, by administration."""
    from dap.models import threshold_rd as rdm
    res = rdm.run()
    theme.apply()
    fig, axes = plt.subplots(2, 2, figsize=(12.5, 8.6), gridspec_kw={"hspace": 0.55, "wspace": 0.62})
    blue, ink = theme.SERIES[0], theme.TEXT

    def dots(ax, labels, est, lo, hi, colors, xlabel, ref=0):
        y = np.arange(len(labels))[::-1]
        for yi, e, a_, b_, c in zip(y, est, lo, hi, colors, strict=True):
            ax.hlines(yi, a_, b_, color=c, lw=2, alpha=0.55)
            ax.plot(e, yi, "o", ms=7, color=c, mec=theme.SURFACE, mew=1.5)
        ax.axvline(ref, color=theme.TEXT_2, lw=1)
        ax.set_yticks(y, labels)
        ax.set_xlabel(xlabel)
        ax.grid(axis="x", color=theme.GRID)
        ax.grid(axis="y", visible=False)

    s, pl = res["sensitivity"], res["placebo"]
    labs = list(s.index) + [f"placebo cutoff {r:g}×" for r in pl.cutoff_ratio]
    est = list(s.coef * 100) + list(pl.coef * 100)
    lo = list(s.rb_lo * 100) + list(pl.rb_lo * 100)
    hi = list(s.rb_hi * 100) + list(pl.rb_hi * 100)
    cols = [ink] + [blue] * (len(s) - 1) + [theme.NEUTRAL] * len(pl)
    dots(axes[0, 0], labs, est, lo, hi, cols, "Jump in approval, pts (robust 95% CI)")
    theme.title(axes[0, 0], "The jump is positive in every specification", "but its interval spans 0 in several")

    bal = res["balance"]
    z = bal.coef / bal.se
    dots(axes[0, 1], [str(x) for x in bal.label], z, z - 1.96, z + 1.96, [blue] * len(bal),
         "Jump in the covariate ÷ its SE (z; ±1.96 band)")
    axes[0, 1].axvspan(-1.96, 1.96, color=theme.GRID, alpha=0.4, lw=0, zorder=0)
    theme.title(axes[0, 1], "Requests just either side look alike", "1 of 7 covariates has p ≈ 0.05 (election year)")

    lp = res["local_lpm"]
    ax = axes[1, 0]
    y = np.arange(len(lp))[::-1].astype(float)
    for off, col, gap, se, lab in ((0.15, theme.NEUTRAL, "gap_below_pp", "se_below_pp", "just below 1×"),
                                   (-0.15, blue, "gap_above_pp", "se_above_pp", "just above 1×")):
        ax.hlines(y + off, lp[gap] - 1.96 * lp[se], lp[gap] + 1.96 * lp[se], color=col, lw=2, alpha=0.55)
        ax.plot(lp[gap], y + off, "o", ms=7, color=col, mec=theme.SURFACE, mew=1.5, label=lab)
    ax.axvline(0, color=theme.TEXT_2, lw=1)
    ax.set_yticks(y, [str(x) for x in lp.label])
    ax.set_xlabel("Approval gap, pts (95% CI, clustered by state)")
    ax.grid(axis="x", color=theme.GRID)
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower left", fontsize=8.5, bbox_to_anchor=(0, 1.0), ncol=2, borderaxespad=0.1)
    theme.title(ax, "No political gap near the threshold", " ")

    ba = res["by_admin"]
    dots(axes[1, 1], [f"{a} (n={int(r.n_left + r.n_right)})" for a, r in ba.iterrows()], ba.coef * 100,
         ba.ci_lo * 100, ba.ci_hi * 100, [blue] * len(ba), "Jump in approval, pts (95% CI, pooled bandwidth)")
    theme.title(axes[1, 1], "By administration, intervals are wide",
                f"Biden +{ba.loc['Biden', 'coef'] * 100:.0f} pts (Holm p = {ba.loc['Biden', 'p_holm']:.2f}); "
                "others not significant")
    theme.source(fig, "Proxy RD at NOAA damage per capita = FEMA's statewide indicator, major-disaster requests "
                      "1996–2026 with NOAA damage > 0. Placebo cutoffs use only data on their own side of 1×. "
                      "Political gaps: local linear probability model\nwithin the main bandwidth (triangular "
                      "weights). SEs clustered by state. Associations only.")
    fig.subplots_adjust(left=0.2, right=0.98, top=0.92, bottom=0.11)
    return theme.save(fig, "p18_rd_checks")


# ---------------------------------------------------------------- P19 robustness
def _p19(name: str) -> pd.DataFrame:
    from dap.models import robustness as rb
    f = rb.TABLES / f"p19_{name}.csv"
    if not f.exists():
        rb.main()
    return pd.read_csv(f)


_P19_ROWS = {"approval": "Approval\n(AME, pct. points)", "ppml": "PA dollars\n(PPML, % difference)",
             "timing": "Time to decision\n(hazard ratio, log scale)"}
_P19_FMT = {"approval": "{:+.1f} pts", "ppml": "{:+.0f}%", "timing": "HR {:.2f}"}


def fig_spec_curve() -> list:
    """Chart 6 (P19): specification curves for the swing-state and co-partisan-governor estimates."""
    from dap.models import robustness as rb
    sc = _p19("spec_curve")
    theme.apply()
    fig, axes = plt.subplots(3, 2, figsize=(12, 10), gridspec_kw={"hspace": 0.42, "wspace": 0.16})
    for j, term in enumerate(rb.FOCUS):
        for i, model in enumerate(rb.MODELS):
            ax = axes[i, j]
            g = sc[(sc.model == model) & (sc.term == term)].sort_values("est").reset_index(drop=True)
            null = 1.0 if model == "timing" else 0.0
            x = np.arange(1, len(g) + 1)
            sig = g.p < 0.05
            col = theme.SERIES[0]
            ax.vlines(x, g.lo, g.hi, color=col, alpha=0.28, lw=1.2)
            ax.plot(x[~sig], g.est[~sig], "o", ms=4.5, mfc=theme.SURFACE, mec=col, mew=1.2, ls="none")
            ax.plot(x[sig], g.est[sig], "o", ms=4.5, color=col, mec=col, ls="none")
            mk = (g.swing_def == "swing5") & (g.damage == "main") & (g["sample"] == "main")
            k = int(np.flatnonzero(mk)[0])
            ax.plot(x[k], g.est[k], "o", ms=10, mfc="none", mec=theme.TEXT, mew=1.6)
            lo_y, hi_y = {"timing": (0.65, 1.45), "ppml": (-80, 160), "approval": (-16, 12)}[model]
            yv = np.log(g.est[k]) if model == "timing" else g.est[k]
            frac = (yv - (np.log(lo_y) if model == "timing" else lo_y)) / (
                (np.log(hi_y) - np.log(lo_y)) if model == "timing" else hi_y - lo_y)
            up = frac < 0.55
            ax.annotate("Main\nspec", (x[k], g.est[k]), xytext=(0, 14 if up else -14), textcoords="offset points",
                        ha="center", va="bottom" if up else "top", fontsize=8, color=theme.TEXT,
                        path_effects=[pe.withStroke(linewidth=3, foreground=theme.SURFACE)])
            ax.axhline(null, color=theme.TEXT_2, lw=1)
            if model == "timing":
                ax.set_yscale("log")
                ax.set_yticks([0.7, 0.85, 1, 1.2, 1.4], ["0.7", "0.85", "1", "1.2", "1.4"])
                ax.minorticks_off()
                ax.set_ylim(0.65, 1.45)
            elif model == "ppml":
                ax.set_ylim(-80, 160)
                ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "0%" if v == 0 else theme.minus(f"{v:+.0f}%")))
            else:
                ax.set_ylim(-16, 12)
                ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "0" if v == 0 else theme.minus(f"{v:+.0f}")))
            lo_clip = g.lo < ax.get_ylim()[0]
            hi_clip = g.hi > ax.get_ylim()[1]
            ax.plot(x[lo_clip], np.full(lo_clip.sum(), ax.get_ylim()[0]), "v", ms=3.5, color=col, alpha=0.6,
                    clip_on=False)
            ax.plot(x[hi_clip], np.full(hi_clip.sum(), ax.get_ylim()[1]), "^", ms=3.5, color=col, alpha=0.6,
                    clip_on=False)
            ax.set_xlim(0, len(g) + 1)
            ax.set_xticks([1, len(g) // 2, len(g)])
            same = (np.sign(g.est - null) == np.sign(g.est.median() - null)).mean()
            direction = {True: "above", False: "below"}[bool(g.est.median() > null)]
            ax.text(0.02, 0.96, theme.minus(f"Median {_P19_FMT[model].format(g.est.median())} · {same:.0%} "
                                            f"{direction} {'1' if model == 'timing' else '0'} · {sig.sum()} of "
                                            f"{len(g)} with p < 0.05"),
                    transform=ax.transAxes, fontsize=8.5, color=theme.TEXT, va="top",
                    path_effects=[pe.withStroke(linewidth=3, foreground=theme.SURFACE)])
            if j == 0:
                ax.set_ylabel(_P19_ROWS[model], fontsize=9.5)
            if i == 2:
                ax.set_xlabel("Specification, sorted by estimate", fontsize=9)
            if i == 0:
                ax.set_title({"swing": "Swing state", "gov_copartisan": "Governor in president's party"}[term],
                             fontsize=11.5, loc="left", pad=8)
    fig.suptitle("Across 96 specifications, co-partisan governors see slightly higher approval; swing-state "
                 "estimates stay null", x=0.06, ha="left", fontsize=13, fontweight="bold", y=0.995)
    fig.text(0.06, 0.945, "Each dot is one specification: 6 swing definitions × 4 damage measures × 4 samples "
             "(with or without catastrophes and 2020). Filled = p < 0.05; lines = 95% CI\n(clustered by state). "
             "Approval: logit, 1996–2026. PA dollars: PPML, approved declarations 1999–2026, 2025 $. "
             "Timing: Cox, any decision within 180 days.", fontsize=9.5, color=theme.TEXT_2)
    theme.source(fig, "Swing definitions: previous presidential margin < 3, 5 or 10 pts; two-party share 46–54% "
                      "(National Popular Vote's \"closely divided\"); two-election average margin < 5; flipped "
                      "at one of the last two elections.\nDamage: NOAA property + crops ÷ threshold; property "
                      "only; the other functional form; deaths, counties and events only. Catastrophes: "
                      "the costliest hurricanes since 2004 and the 2025 LA fires.\nSources: OpenFEMA, NOAA "
                      "Storm Events, MEDSL, NCEI. Associations, not causal effects.")
    fig.subplots_adjust(left=0.1, right=0.98, top=0.89, bottom=0.12)
    return theme.save(fig, "chart6_spec_curve")


def fig_robustness_oat() -> list:
    """P19: pooled estimates for each political variable, changing one analysis choice at a time."""
    from dap.models import robustness as rb
    o = _p19("oat")
    o = o[o.admin == "Pooled"]
    order = [(r[0], r[1], r[2], r[3]) for r in rb.ONE_AT_A_TIME]
    lab = {**{("swing", s): d for s, d in rb.SWING_DEFS.items()}, **{("damage", g): d for g, d in rb.DAMAGE_DEFS.items()},
           **{("sample", s): d for s, d in rb.SAMPLE_DEFS.items()}}
    lab[("damage", "counts")] = "No dollars (deaths, counties, events)"
    rows = []
    for dim, sw, dmg, smp in order:
        key = {"swing": sw, "damage": dmg, "sample": smp}[dim]
        rows.append((dim, sw, dmg, smp, lab[(dim, key)]))
    y = np.arange(len(rows))[::-1].astype(float)
    gaps = {"damage": 0.5, "sample": 1.0}
    for i, r in enumerate(rows):
        y[i] -= gaps.get(r[0], 0)
    terms = rb.POLITICAL
    theme.apply()
    fig, axes = plt.subplots(3, len(terms), figsize=(15, 11.5), sharey=True,
                             gridspec_kw={"hspace": 0.38, "wspace": 0.1})
    lims = {"approval": (-16, 12), "ppml": (-70, 140), "timing": (0.6, 1.6)}
    for i, model in enumerate(rb.MODELS):
        for j, term in enumerate(terms):
            ax = axes[i, j]
            null = 1.0 if model == "timing" else 0.0
            lo_x, hi_x = lims[model]
            for yi, (dim, sw, dmg, smp, _) in zip(y, rows, strict=True):
                t = o[(o.model == model) & (o.term == term) & (o.swing_def == sw) & (o.damage == dmg)
                      & (o["sample"] == smp)].iloc[0]
                col = theme.TEXT if (dim == "swing" and sw == "swing5") else theme.SERIES[0]
                ax.hlines(yi, max(t.lo, lo_x), min(t.hi, hi_x), color=col, lw=2, alpha=0.45)
                for edge, cond, mk in ((lo_x, t.lo < lo_x, "<"), (hi_x, t.hi > hi_x, ">")):
                    if cond:
                        ax.plot(edge, yi, mk, color=col, ms=4.5, alpha=0.7, clip_on=False)
                filled = t.p < 0.05
                ax.plot(t.est, yi, "o", ms=6, color=col, mfc=col if filled else theme.SURFACE, mec=col, mew=1.4)
            ax.axvline(null, color=theme.TEXT_2, lw=1)
            if model == "timing":
                ax.set_xscale("log")
                ax.set_xticks([0.7, 1, 1.4], ["0.7", "1", "1.4"])
                ax.minorticks_off()
            ax.set_xlim(lo_x, hi_x)
            if model == "ppml":
                ax.set_xticks([-50, 0, 50, 100])
                ax.xaxis.set_major_formatter(StrMethodFormatter("{x:+.0f}%"))
                ax.tick_params(axis="x", labelsize=8.5)
            ax.tick_params(axis="y", length=0)
            ax.grid(axis="x", color=theme.GRID)
            ax.grid(axis="y", visible=False)
            if i == 0:
                ax.set_title(ap.LABELS[term].replace(" (margin < 5 pts)", "").replace(
                    "Governor in president's party", "Governor in\npresident's party").replace(
                    "State voted for president's party", "State voted for\npresident's party").replace(
                    "Senator on a FEMA committee", "Senator on a\nFEMA committee").replace(
                    "Presidential election year", "Presidential\nelection year").replace(
                    "Swing state", "Swing state\n(definition varies)"), fontsize=10, loc="center", pad=6)
            if j == 0:
                ax.set_ylabel(_P19_ROWS[model].replace("\n", " "), fontsize=10, labelpad=8)
        axes[i, 0].set_yticks(y, [r[4] for r in rows], fontsize=8.5)
    for i in range(3):
        for yy, txt in ((y[0] + 0.7, "Swing definition"), (y[6] + 0.7, "Damage measure"), (y[9] + 0.7, "Sample")):
            axes[i, 0].text(-0.02, yy, txt, transform=axes[i, 0].get_yaxis_transform(), ha="right", va="center",
                            fontsize=8.5, fontweight="bold", color=theme.TEXT)
    fig.suptitle("Co-partisan PA gap rests on catastrophes and the election-year timing gap on 2020; other "
                 "estimates barely move", x=0.06, ha="left", fontsize=13, fontweight="bold", y=0.995)
    fig.text(0.06, 0.955, "Pooled estimates (95% CI, clustered by state), changing one analysis choice at a time "
             "from the main specification (dark). Filled = p < 0.05.", fontsize=9.5, color=theme.TEXT_2)
    theme.source(fig, "Approval: logit AME, 1996–2026. PA dollars: PPML, approved declarations 1999–2026, 2025 $. "
                      "Timing: Cox, any decision within 180 days. Swing definitions change only the swing term; "
                      "the other columns show how the remaining estimates respond.\nSources: OpenFEMA, NOAA Storm "
                      "Events, MEDSL, NCEI. Associations, not causal effects.")
    fig.subplots_adjust(left=0.2, right=0.98, top=0.9, bottom=0.08)
    return theme.save(fig, "p19_robustness_oat")


def fig_robustness_admin() -> list:
    """P19: by administration, how many of the 11 one-at-a-time variants give p < 0.05, and in which direction."""
    from matplotlib.colors import LinearSegmentedColormap

    from dap.models import robustness as rb
    o = _p19("oat")
    b = o[o.admin != "Pooled"]
    terms = rb.POLITICAL
    short = {"swing": "Swing\nstate", "gov_copartisan": "Co-partisan\ngovernor",
             "state_won_by_pres_party": "Voted for\npres. party", "sen_on_fema_committee": "FEMA cmte.\nsenator",
             "pres_election_year": "Election\nyear"}
    cmap = LinearSegmentedColormap.from_list("seq", ["#ffffff", "#cfe2f9", "#7fb2ee", "#257de0", "#0f4f99"])
    theme.apply()
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.4), gridspec_kw={"wspace": 0.08})
    for ax, model in zip(axes, rb.MODELS, strict=True):
        null = 1.0 if model == "timing" else 0.0
        mat = np.full((len(ap.ADMINS), len(terms)), np.nan)
        for r, a in enumerate(ap.ADMINS):
            for c, t in enumerate(terms):
                g = b[(b.model == model) & (b.admin == a) & (b.term == t)].dropna(subset=["p"])
                if g.empty:
                    ax.text(c, r, "n/a", ha="center", va="center", fontsize=8, color=theme.TEXT_2)
                    continue
                k = int((g.p < 0.05).sum())
                mat[r, c] = k / len(g)
                pos = int(((g.est - null) > 0).sum())
                arrow = "▲" if pos > len(g) / 2 else "▼"
                holm = int((g.p_holm < 0.05).sum())
                txt = f"{k}/{len(g)} {arrow}" + (f"\nHolm {holm}" if holm else "")
                ax.text(c, r, txt, ha="center", va="center", fontsize=8.5,
                        color=theme.SURFACE if mat[r, c] > 0.6 else theme.TEXT)
        ax.imshow(mat, cmap=cmap, vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(terms)), [short[t] for t in terms], fontsize=8)
        ax.set_yticks(range(len(ap.ADMINS)), ap.ADMINS if model == "approval" else [""] * len(ap.ADMINS))
        ax.tick_params(length=0)
        ax.grid(False)
        ax.set_xticks(np.arange(-0.5, len(terms)), minor=True)
        ax.set_yticks(np.arange(-0.5, len(ap.ADMINS)), minor=True)
        ax.grid(which="minor", color=theme.SURFACE, lw=2)
        ax.set_title(_P19_ROWS[model].replace("\n", " ").replace(", log scale", ""), fontsize=10.5,
                     loc="left", pad=8)
    fig.suptitle("By administration, few estimates hold across analysis choices, and they point in different "
                 "directions", x=0.06, ha="left", fontsize=13, fontweight="bold", y=1.0)
    fig.text(0.06, 0.905, "Each cell: how many of the 11 one-at-a-time variants give p < 0.05 (darker = more), and "
             "the direction in most variants (▲ higher approval / more PA / faster decision; ▼ the reverse).\n"
             "“Holm k”: variants in which the estimate survives Holm correction across that model's "
             "30 administration × variable tests.", fontsize=9.5, color=theme.TEXT_2)
    theme.source(fig, "Per-administration models use FEMA-region rather than state fixed effects. Trump II covers "
                      "requests to 2026 (66 PPML declarations, with PA still accruing); n/a: no variation "
                      "(e.g. no election year).\nSources: OpenFEMA, NOAA Storm Events, MEDSL. Associations, not "
                      "causal effects.")
    fig.subplots_adjust(left=0.08, right=0.99, top=0.8, bottom=0.17)
    return theme.save(fig, "p19_robustness_admin")


# ---------------------------------------------------------------- P20 observed vs expected
def fig_expected() -> list:
    """P20: each administration's first ~15 months, observed vs predicted by a model fitted on earlier data."""
    from dap.models import expected as ex
    f = ex.TABLES / "p20_approval.csv"
    if not f.exists():
        ex.main()
    a = pd.read_csv(f).set_index("admin").reindex(ex.COHORTS)
    t = pd.read_csv(ex.TABLES / "p20_timing.csv").set_index("admin").reindex(ex.COHORTS)
    theme.apply()
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.6), sharey=True, gridspec_kw={"wspace": 0.12})
    y = np.arange(len(ex.COHORTS))[::-1].astype(float)
    exp_col, obs_col = theme.NEUTRAL, theme.SERIES[0]

    def row(ax, yi, lo, hi, e, o, scale=100):
        ax.hlines(yi, lo * scale, hi * scale, color=exp_col, lw=7, alpha=0.35, capstyle="round")
        ax.plot(e * scale, yi, "|", ms=14, mew=2, color=exp_col)
        ax.plot(o * scale, yi, "o", ms=8, color=obs_col, mec=theme.SURFACE, mew=1.5, zorder=3)

    ax = axes[0]
    for yi, r in zip(y, a.itertuples(), strict=True):
        row(ax, yi, r.lo, r.hi, r.expected, r.observed)
        ax.text(101, yi, f"{r.observed:.0%} vs {r.expected:.0%}", va="center", fontsize=8.5, color=theme.TEXT)
    ax.set_xlim(50, 112)
    ax.set_title("Approval rate, all requests", fontsize=11, loc="left", pad=8)

    ax = axes[1]
    for yi, r in zip(y, a.itertuples(), strict=True):
        for dy, g, mk in ((0.17, "copartisan", "o"), (-0.17, "other", "D")):
            lo, hi, e, o = (getattr(r, f"{g}_{k}") for k in ("lo", "hi", "expected", "observed"))
            ax.hlines(yi + dy, lo * 100, hi * 100, color=exp_col, lw=5, alpha=0.35, capstyle="round")
            ax.plot(e * 100, yi + dy, "|", ms=10, mew=2, color=exp_col)
            ax.plot(o * 100, yi + dy, mk, ms=6.5, color=theme.SERIES[0] if g == "copartisan" else theme.SERIES[1],
                    mec=theme.SURFACE, mew=1.2, zorder=3)
    ax.set_xlim(40, 112)
    ax.set_title("Approval rate, by governor's party", fontsize=11, loc="left", pad=8)

    ax = axes[2]
    for yi, r in zip(y, t.itertuples(), strict=True):
        row(ax, yi, r.d30_lo, r.d30_hi, r.expected_30d, r.observed_30d)
        ax.text(101, yi, f"median {r.observed_median:.0f} d\n(exp. {r.expected_median:.0f})", va="center",
                fontsize=8, color=theme.TEXT)
    ax.set_xlim(0, 125)
    ax.set_title("Share decided within 30 days", fontsize=11, loc="left", pad=8)

    for ax in axes:
        ax.xaxis.set_major_formatter(StrMethodFormatter("{x:.0f}%"))
        ax.set_xticks([v for v in (0, 25, 50, 75, 100) if ax.get_xlim()[0] <= v <= 100])
        ax.grid(axis="x", color=theme.GRID)
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(y, [f"{r.Index}\n{r.start[:7]} to {r.end[:7]} (n={r.n})" for r in a.itertuples()],
                       fontsize=9)
    h = [plt.Line2D([], [], color=obs_col, marker="o", ls="none", ms=8, label="Observed"),
         plt.Line2D([], [], color=exp_col, marker="|", ms=12, mew=2, lw=7, alpha=0.5,
                    label="Expected from earlier data, predecessor's norms (95% prediction interval)"),
         plt.Line2D([], [], color=theme.SERIES[0], marker="o", ls="none", ms=6.5,
                    label="Middle panel: governor in president's party"),
         plt.Line2D([], [], color=theme.SERIES[1], marker="D", ls="none", ms=6.5, label="other governors")]
    fig.legend(handles=h, loc="upper left", bbox_to_anchor=(0.06, 0.89), ncol=4, fontsize=9, handlelength=2.5)
    fig.suptitle("Trump II approved fewer requests than the historical model predicts, the shortfall concentrated "
                 "in states with governors of the other party", x=0.06, ha="left", fontsize=13, fontweight="bold",
                 y=0.995)
    fig.text(0.06, 0.925, f"Requests made in each administration's first {ex.WINDOW_DAYS} days (20 Jan to 10 Apr of "
             "the next year), major disasters, 50 states + DC, NOAA-covered hazards. Models fitted only on requests "
             "decided before that inauguration.", fontsize=9.5, color=theme.TEXT_2)
    theme.source(fig, "Approval: P13 logit (FEMA-region, hazard and administration effects; damage and political "
                      "variables). Timing: P17 Cox model, 180-day horizon. Intervals combine parameter and outcome "
                      "uncertainty (2,000 simulations).\nPending requests are not in OpenFEMA: Trump II requests "
                      "still undecided at the 7 Oct 2026 data cut are missing. Sources: OpenFEMA, NOAA Storm Events, "
                      "MEDSL. Associations, not evidence of intent.")
    fig.subplots_adjust(left=0.13, right=0.98, top=0.78, bottom=0.16)
    return theme.save(fig, "p20_observed_vs_expected")


ALL = [fig_threshold_real, fig_requests_per_year, fig_noaa_damage_by_year, fig_damage_linkage,
       fig_declarations_election_years, fig_admin_comparison, fig_approval_ame,
       fig_hero_approval_curves, fig_aid_ppml, fig_chart2_admin, fig_timing_cif, fig_timing_hr,
       fig_rd_chart5, fig_rd_checks, fig_spec_curve, fig_robustness_oat, fig_robustness_admin,
       fig_expected]

if __name__ == "__main__":
    for f in ALL:
        for p in f():
            print(p)
