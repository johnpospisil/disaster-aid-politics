"""P24: validate the report. Every number written into the prose of report/index.qmd (and the README findings)
is listed here with the value the text states, then recomputed from reports/tables/ and, where a check can be
done without the model code, independently from data/processed/requests_analysis.parquet.

`python -m dap.validate` writes reports/validation/p24_claims.csv and p24_neutrality.csv and prints a summary.
A claim passes when |recomputed − reported| <= tol (in the units the text uses, after its rounding).
"""

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from dap.build import politics as po
from dap.ingest import thresholds as th
from dap.models import aid_ppml as pp
from dap.models import approval as ap

ROOT = Path(__file__).resolve().parents[2]
T = ROOT / "reports" / "tables"
OUT = ROOT / "reports" / "validation"
REPORT = ROOT / "report" / "index.qmd"
NEUTRAL_FILES = [REPORT, ROOT / "README.md", ROOT / "reports" / "figures" / "README.md", ROOT / "app" / "index.html",
                 ROOT / "reports" / "distribution" / "posts.md", ROOT / "site" / "index.html",
                 ROOT / "dataset" / "README.md"]
ADMINS = ap.ADMINS
ALL_ADMINS = ["Carter", "Reagan", "Bush 41", *ADMINS]


@dataclass
class Claim:
    id: str
    section: str
    text: str
    reported: float
    recomputed: float
    tol: float
    source: str          # "table" (reports/tables) or "independent" (recomputed from the parquet)

    @property
    def ok(self) -> bool:
        return bool(np.isfinite(self.recomputed) and abs(self.recomputed - self.reported) <= self.tol + 1e-9)


def read(name: str, **kw) -> pd.DataFrame:
    return pd.read_csv(T / f"{name}.csv", **kw)


def _pct(x: float) -> float:
    return 100 * x


def claims() -> list[Claim]:
    d = pd.read_parquet(po.OUT)
    c: list[Claim] = []
    add = lambda *a: c.append(Claim(*a))

    # ---- Data
    add("data.requests", "Data", "4,914 requests in the stacked table", 4914, len(d), 0, "independent")
    fy26 = th.threshold_for(pd.Timestamp("2026-06-01"), "statewide")
    add("data.fy2026", "The question", "Statewide indicator $1.94 per resident in FY2026 (P24: was $1.97)", 1.94, round(float(fy26), 2), 0, "independent")
    sandy = d[(d.state == "NY") & d.incident_name.str.upper().str.contains("SANDY", na=False) & (d.approved == 1)
              & (d.request_type == "major_disaster")]
    add("data.sandy_noaa", "Data", "NOAA records $25 million for Sandy in NY ($m)", 25, sandy.noaa_dmg_2025.sum() / 1e6, 0.5, "independent")
    add("data.sandy_pa", "Data", "$20.8 bn federal PA for Sandy in NY ($bn)", 20.8, sandy.pa_fed_2025.sum() / 1e9, 0.05, "independent")

    # ---- Approval (P13)
    w = ap.sample(d)
    m, used, _ = ap.fit_logit(w, ["state", "hazard_group", "admin"])
    ame = read("p13_approval_pooled_ame", index_col=0)
    lpm = read("p13_approval_lpm", index_col=0)
    add("appr.n", "Key findings", "1,924 major-disaster requests 1996–2026 in the approval model", 1924, int(m.nobs), 0, "independent")
    add("appr.rate", "Results: approval", "Requests approved 85% of the time 1996–2026", 85, _pct(used.approved.mean()), 0.5, "independent")
    add("appr.damage", "Results: approval", "Damage AME about 7 pts per log unit", 7, ame.loc["log_dmg_ratio", "ame_pp"], 0.5, "table")
    add("appr.deaths", "Results: approval", "Deaths AME about 5 pts per log unit", 5, ame.loc["log_deaths", "ame_pp"], 0.5, "table")
    add("appr.gov", "Results: approval", "Co-partisan governor +3.3 pts", 3.3, ame.loc["gov_copartisan", "ame_pp"], 0.05, "table")
    add("appr.gov_p", "Results: approval", "Co-partisan governor p = 0.057", 0.057, ame.loc["gov_copartisan", "p"], 0.0005, "table")
    add("appr.gov_lpm_p", "Results: approval", "Co-partisan governor LPM p = 0.04", 0.04, lpm.loc["gov_copartisan", "p"], 0.005, "table")
    add("appr.swing", "Results: approval", "Swing state −5.2 pts", -5.2, ame.loc["swing", "ame_pp"], 0.05, "table")
    others = ame.loc[["state_won_by_pres_party", "sen_on_fema_committee", "pres_election_year"], "ame_pp"].abs().max()
    add("appr.others_small", "Results: approval", "Other three political variables near zero (max |AME| ≤ 2 pts)", 0, others, 2, "table")
    add("elect.approval", "Election years", "Election-year request −1.6 pts", -1.6, ame.loc["pres_election_year", "ame_pp"], 0.05, "table")
    hero = read("p14_hero_curves")
    lo_end = hero[hero.ratio == 0.01].p
    add("hero.low_min", "Key findings", "Predicted approval ~69% at small events (lowest curve)", 69, _pct(lo_end.min()), 1, "table")
    add("hero.low_max", "Key findings", "Predicted approval ~78% at small events (highest curve)", 78, _pct(lo_end.max()), 1, "table")
    add("hero.high", "Key findings", "About 99% for the largest", 99, _pct(hero[hero.ratio == hero.ratio.max()].p.mean()), 1, "table")
    adj = ap.adjusted_by_admin(m, used)
    for a, v in zip(ADMINS, [86, 84, 86, 88, 86, 77], strict=True):
        add(f"adj.{a}", "Results: timing", f"Damage-adjusted approval {a} {v}%", v, _pct(adj.loc[a, "p"]), 0.5, "independent")
    add("adj.t2_lo", "Results: timing", "Trump II adjusted interval low 68% (P24: was 69%)", 68, _pct(adj.loc["Trump II", "lo"]), 0.5, "independent")
    add("adj.t2_hi", "Results: timing", "Trump II adjusted interval high 83%", 83, _pct(adj.loc["Trump II", "hi"]), 0.5, "independent")
    by = read("p13_approval_by_admin_ame", index_col=0)
    pol = by[by.index.isin(ap.POLITICAL)]
    add("byadmin.holm", "By administration", "No by-administration estimate survives Holm (min p_holm > 0.05)", 1, float(pol.p_holm.min() > 0.05), 0, "table")
    add("byadmin.n_min", "Limitations", "By-administration models have 99 requests at the smallest", 99, by.n.min(), 0, "table")
    add("byadmin.n_max", "Limitations", "… and 517 at the largest", 517, by.n.max(), 0, "table")
    add("byadmin.n_est", "By administration", "29 political estimates by administration", 29, len(pol), 0, "table")

    # ---- Aid (P15/P16)
    a = pp.sample(d)
    add("pa.n", "Results: aid", "1,392 approved declarations 1999–2026 in the PPML (P26: was 1,329)", 1392, len(a), 0, "independent")
    add("pa.total", "Results: aid", "$164 bn PA (2025 $) (P26: was $162 bn)", 164, a.pa_fed_2025.sum() / 1e9, 0.5, "independent")
    s = a.pa_fed_2025.sort_values(ascending=False)
    top1 = s.head(int(np.ceil(0.01 * len(s)))).sum() / s.sum()
    add("pa.top1", "Results: aid", "Largest 1% of declarations hold half of all PA", 50, _pct(top1), 5, "independent")
    ks = a[a.incident_name.str.upper().str.contains("KATRINA", na=False) & (a.state == "LA")
           | a.incident_name.str.upper().str.contains("SANDY", na=False) & (a.state == "NY")].pa_fed_2025.sum() / s.sum()
    add("pa.katrina_sandy", "Results: aid", "Katrina (LA) and Sandy (NY) hold about a quarter", 25, _pct(ks), 3, "independent")
    ppml, trim, lo = (read(n, index_col=0) for n in ("p15_ppml_pooled", "p15_ppml_trim", "p15_log_ols"))
    add("pa.gov", "Results: aid", "Co-partisan governor about a third more PA (+33%; P26: was +34%)", 33, ppml.loc["gov_copartisan", "pct"], 0.5, "table")
    add("pa.gov_trim", "Results: aid", "+13% without the 10 largest (P26: was +14%)", 13, trim.loc["gov_copartisan", "pct"], 0.5, "table")
    add("pa.gov_trim_ns", "Results: aid", "… not significant (p > 0.05)", 1, float(trim.loc["gov_copartisan", "p"] > 0.05), 0, "table")
    add("pa.gov_eq", "Results: aid", "+1% equal weight (P26: was +4%)", 1, lo.loc["gov_copartisan", "pct"], 0.5, "table")
    add("pa.elect", "Results: aid", "Election-year gap +44% (P26: was +46%)", 44, ppml.loc["pres_election_year", "pct"], 0.5, "table")
    sc = read("p19_spec_curve")
    oat = read("p19_oat")
    nc = oat[(oat.model == "ppml") & (oat.term == "pres_election_year") & (oat.admin == "Pooled") & (oat["sample"] == "no_cat")]
    add("pa.elect_nocat", "Results: aid", "Election-year gap +35% without catastrophes", 35, nc.est.iloc[0] if len(nc) else np.nan, 0.5, "table")
    sa = read("p16_state_aid").set_index("state")
    add("map.az", "Results: aid", "PA per NOAA dollar lowest in Arizona, 2¢", 2, 100 * sa.pa_per_dollar.min() if sa.pa_per_dollar.idxmin() == "AZ" else np.nan, 0.5, "table")
    add("map.ny", "Results: aid", "Highest in New York, $3.89", 3.89, sa.pa_per_dollar.max() if sa.pa_per_dollar.idxmax() == "NY" else np.nan, 0.005, "table")
    g = a.groupby("state")[["pa_fed_2025", "noaa_dmg_2025"]].sum()
    add("map.ny_indep", "Results: aid", "New York $3.89 per NOAA dollar (recomputed)", 3.89, g.loc["NY"].pa_fed_2025 / g.loc["NY"].noaa_dmg_2025, 0.005, "independent")
    top10 = a.nlargest(10, "pa_fed_2025")
    parties = {ap_: ("D" if ap_ in ("Clinton", "Obama", "Biden") else "R") for ap_ in ADMINS}
    add("pa.top10_both", "Results: aid", "The 10 largest declarations come from administrations of both parties", 2,
        top10.admin.map(parties).nunique(), 0, "independent")

    # ---- Timing (P17/P19)
    km = read("p17_km_admin").set_index("admin")
    for adm, v in [("Bush 43", 11), ("Obama", 12), ("Trump I", 16), ("Biden", 20), ("Trump II", 50)]:
        tol = 1 if adm in ("Bush 43", "Obama") else 0          # "11–12 days" covers both
        add(f"km.{adm}", "Key findings / timing", f"Median wait {adm} {v} days", v, km.loc[adm, "median_days"], tol, "table")
    week = km.loc[["Reagan", "Bush 41", "Clinton"], "median_days"]
    add("km.week", "Key findings", "About a week Reagan–Clinton (max of medians ≤ 8)", 7, week.max(), 1, "table")
    d30 = km.decided_30d
    add("km.30_lo", "Results: timing", "Decided within 30 days 84% (low, Reagan–Obama)", 84, _pct(d30.loc["Reagan":"Obama"].min()), 0.5, "table")
    add("km.30_hi", "Results: timing", "… 92% (high, Reagan–Obama)", 92, _pct(d30.loc["Reagan":"Obama"].max()), 0.5, "table")
    add("km.30_t1", "Results: timing", "72% Trump I", 72, _pct(d30.loc["Trump I"]), 0.5, "table")
    add("km.30_b", "Results: timing", "72% Biden", 72, _pct(d30.loc["Biden"]), 0.5, "table")
    add("km.30_t2", "Results: timing", "25% Trump II", 25, _pct(d30.loc["Trump II"]), 0.5, "table")
    cox, cox20 = read("p17_cox_pooled", index_col=0), read("p17_cox_no2020", index_col=0)
    dec = cox[cox.outcome == "decision"]
    add("cox.damage", "Results: timing", "Damage raises the decision hazard by 27%", 27, 100 * (dec.loc["log_dmg_ratio", "hr"] - 1), 0.5, "table")
    add("cox.elect", "Results: timing", "Election-year HR 0.87", 0.87, dec.loc["pres_election_year", "hr"], 0.005, "table")
    d20 = cox20[cox20.outcome == "decision"]
    add("cox.elect_no2020", "Results: timing", "Without 2020 HR 0.91", 0.91, d20.loc["pres_election_year", "hr"], 0.005, "table")
    add("cox.elect_no2020_p", "Results: timing", "… p = 0.08", 0.08, d20.loc["pres_election_year", "p"], 0.005, "table")
    cv = read("p19_covid")
    allr, noc = cv[cv.set == "All requests"].set_index("admin"), cv[cv.set != "All requests"].set_index("admin")
    add("covid.n", "Results: timing", "51 COVID-19 requests under Trump I", 51, allr.loc["Trump I", "requests"] - noc.loc["Trump I", "requests"], 0, "table")
    add("covid.n_indep", "Results: timing", "51 COVID-19 requests (recomputed, states + DC, timing sample)", 51,
        int((d.covid & d.state_or_dc & ~d.tribal & (d.admin == "Trump I") & d.timing_valid
             & (d.request_type == "major_disaster")).sum()), 0, "independent")
    add("covid.median", "Results: timing", "Trump I median 21 days without COVID-19", 21, noc.loc["Trump I", "median_days"], 0, "table")

    # ---- Election years (P12)
    ey = read("p12_election_year_summary").set_index("pres_election_year")
    add("elect.decl_e", "Election years", "48 declarations in election years", 48, ey.loc[True, "mean_decl"], 0.5, "table")
    add("elect.decl_o", "Election years", "44 in other years", 44, ey.loc[False, "mean_decl"], 0.5, "table")
    add("elect.ratio", "Election years", "1.13× local trend", 1.13, ey.loc[True, "mean_ratio_to_trend"], 0.005, "table")
    dr = d[(d.request_type == "major_disaster") & (d.approved == 1) & d.state_or_dc & ~d.tribal & ~d.covid]
    yrs = dr.groupby(dr.decision_date.dt.year).size()
    yrs = yrs[(yrs.index >= 1980) & (yrs.index <= 2025)]
    add("elect.decl_e_indep", "Election years", "48 declarations in election years (recomputed, 1980–2025, non-COVID)", 48,
        yrs[yrs.index % 4 == 0].mean(), 0.5, "independent")

    # ---- RD (P18)
    rd = read("p18_rd_main").iloc[0]
    add("rd.jump", "Threshold", "Jump about 11.5 pts", 11.5, 100 * rd.coef, 0.05, "table")
    add("rd.p", "Threshold", "Robust p = 0.053", 0.053, rd.p_robust, 0.0005, "table")
    add("rd.density", "Threshold", "Density test p = 0.60", 0.60, read("p18_rd_density").p.iloc[0], 0.005, "table")
    bal = read("p18_rd_balance")
    add("rd.balance", "Threshold", "Covariates balanced except 1 of 7", 1, int((bal.p_robust < 0.05).sum()), 0, "table")
    add("rd.balance_n", "Threshold", "… of 7 covariates", 7, len(bal), 0, "table")
    plc = read("p18_rd_placebo")
    pcol = "p_robust" if "p_robust" in plc else "p"
    add("rd.placebo", "Threshold", "No jumps at placebo cutoffs (none with p < 0.05)", 0, int((plc[pcol] < 0.05).sum()), 0, "table")
    lpmg = read("p18_rd_local_lpm")
    add("rd.gaps", "Threshold", "All near-threshold political gaps p > 0.19", 1,
        float(lpmg[["p_below", "p_above", "p_diff"]].min().min() > 0.19), 0, "table")
    rba = read("p18_rd_by_admin").set_index("admin")
    add("rd.pos", "Threshold", "Jump positive in 5 of 6 administrations", 5, int((rba.coef > 0).sum()), 0, "table")
    sig = rba[rba.p_robust < 0.05].index.tolist()
    add("rd.biden_only", "Threshold", "Significant only under Biden", 1, float(sig == ["Biden"]), 0, "table")
    add("rd.biden", "Threshold", "Biden +38 pts", 38, 100 * rba.loc["Biden", "coef"], 0.5, "table")
    add("rd.biden_n", "Threshold", "Biden 134 requests near the line", 134, rba.loc["Biden", "n_left"] + rba.loc["Biden", "n_right"], 0, "table")

    # ---- Robustness (P19)
    gc = sc[(sc.model == "approval") & (sc.term == "gov_copartisan")]
    sw = sc[(sc.model == "approval") & (sc.term == "swing")]
    add("spec.n", "Key findings", "96 specifications", 96, len(gc), 0, "table")
    add("spec.gov_min", "Key findings", "Co-partisan governor ≥ +2.9", 2.9, gc.est.min(), 0.05, "table")
    add("spec.gov_max", "Key findings", "… ≤ +4.3", 4.3, gc.est.max(), 0.05, "table")
    add("spec.gov_pmin", "Key findings", "p from 0.01", 0.01, gc.p.min(), 0.005, "table")
    add("spec.gov_pmax", "Key findings", "… to 0.12", 0.12, gc.p.max(), 0.005, "table")
    add("spec.swing_sig", "Key findings", "Swing never higher approval (no positive estimate with p < 0.05)", 0,
        int(((sw.est > 0) & (sw.p < 0.05)).sum()), 0, "table")
    add("spec.swing_defs", "Key findings", "Six swing definitions", 6, sw.swing_def.nunique(), 0, "table")
    from dap.models import robustness as rb
    add("rob.cat_n", "Robustness", "Catastrophe sample drops 70 requests", 70, int(rb.catastrophe_flag(w).sum()), 0, "independent")

    # ---- 2025–26 (P20)
    ea = read("p20_approval").set_index("admin")
    et = read("p20_timing").set_index("admin")
    t2 = ea.loc["Trump II"]
    add("p20.obs", "2025–26", "Trump II approved 69%", 69, _pct(t2.observed), 0.5, "table")
    add("p20.exp", "2025–26", "… vs 87% expected", 87, _pct(t2.expected), 0.5, "table")
    add("p20.lo", "2025–26", "interval 77%", 77, _pct(t2.lo), 0.5, "table")
    add("p20.hi", "2025–26", "… to 94%", 94, _pct(t2.hi), 0.5, "table")
    add("p20.denials", "2025–26", "About 2.4 times the expected denials", 2.4, t2.denied / t2.expected_denials, 0.05, "table")
    add("p20.other_obs", "2025–26", "Other-party governors 52% approved", 52, _pct(t2.other_observed), 0.5, "table")
    add("p20.other_exp", "2025–26", "… vs 85% predicted (P24: was 86%)", 85, _pct(t2.other_expected), 0.5, "table")
    add("p20.co_inside", "2025–26", "Co-partisan governors approved about as predicted (inside PI)", 1,
        float(t2.copartisan_lo <= t2.copartisan_observed <= t2.copartisan_hi), 0, "table")
    ob = ea.loc["Obama"]
    add("p20.obama_obs", "2025–26", "Obama 92% observed", 92, _pct(ob.observed), 0.5, "table")
    add("p20.obama_exp", "2025–26", "… vs 80% predicted", 80, _pct(ob.expected), 0.5, "table")
    add("p20.obama_co", "2025–26", "Obama co-partisan 95% observed", 95, _pct(ob.copartisan_observed), 0.5, "table")
    add("p20.obama_co_exp", "2025–26", "… vs 82% expected", 82, _pct(ob.copartisan_expected), 0.5, "table")
    add("p20.obama_co_above", "2025–26", "… above the interval", 1, float(ob.copartisan_observed > ob.copartisan_hi), 0, "table")
    add("p20.obama_other_inside", "2025–26", "Obama other-party governors about as predicted (inside PI)", 1,
        float(ob.other_lo <= ob.other_observed <= ob.other_hi), 0, "table")
    add("p20.window_n", "Limitations", "About 70 requests per 2025–26 comparison window (mean)", 70, ea.n.mean(), 10, "table")
    for adm in ["Bush 43", "Biden"]:
        add(f"p20.faster_{adm}", "2025–26", f"{adm} decided faster than predicted (30-day share above PI)", 1,
            float(et.loc[adm, "observed_30d"] > et.loc[adm, "d30_hi"]), 0, "table")
    tt = et.loc["Trump II"]
    add("p20.t2_median", "2025–26", "Trump II median 49 days", 49, tt.observed_median, 0, "table")
    add("p20.t2_median_in", "2025–26", "… within the predicted range", 1, float(tt.median_lo <= tt.observed_median <= tt.median_hi), 0, "table")
    add("p20.t2_30", "2025–26", "24% decided within 30 days", 24, _pct(tt.observed_30d), 0.5, "table")
    add("p20.t2_30lo", "2025–26", "… predicted 31%", 31, _pct(tt.d30_lo), 0.5, "table")
    add("p20.t2_30hi", "2025–26", "… to 57%", 57, _pct(tt.d30_hi), 0.5, "table")
    gp = read("p20_gov_party")
    main = gp[gp["sample"] == gp["sample"].iloc[0]].set_index("admin")
    add("p20.raw_co", "2025–26", "Raw Trump II approval 89% co-partisan", 89, _pct(main.loc["Trump II", "mean_copartisan"]), 0.5, "table")
    add("p20.raw_other", "2025–26", "… 60% other", 60, _pct(main.loc["Trump II", "mean_other"]), 0.5, "table")
    add("p20.raw_gap", "2025–26", "29-point gap", 29, main.loc["Trump II", "gap_pts"], 0.5, "table")
    prior = main.drop("Trump II").gap_pts
    add("p20.prior_lo", "2025–26", "Earlier gaps from −5", -5, prior.min(), 0.5, "table")
    add("p20.prior_hi", "2025–26", "… to +11", 11, prior.max(), 0.5, "table")
    # independent: raw Trump II gap from the parquet (states + DC, major disasters)
    t2r = d[(d.admin == "Trump II") & (d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal & d.gov_copartisan.notna()]
    gap = t2r.groupby(t2r.gov_copartisan.astype(bool)).approved.mean()
    add("p20.raw_gap_indep", "2025–26", "29-point gap (recomputed)", 29, 100 * (gap[True] - gap[False]), 0.5, "independent")
    # region split: main (damage-controlled) sample, all decided Trump II requests
    t2r = w[(w.admin == "Trump II") & w.gov_copartisan.notna()]
    r129 = t2r[t2r.region.isin([1, 2, 9]) & ~t2r.gov_copartisan.astype(bool)]
    add("p20.r129_n", "2025–26", "Regions 1, 2, 9: 11 other-party requests", 11, len(r129), 0, "independent")
    add("p20.r129_ok", "2025–26", "… 3 approved", 3, int(r129.approved.sum()), 0, "independent")
    mixed = t2r.groupby("region").gov_copartisan.agg(lambda x: x.astype(bool).nunique() == 2)
    mx = t2r[t2r.region.isin(mixed[mixed].index)]
    mg = mx.groupby(mx.gov_copartisan.astype(bool)).approved.mean()
    add("p20.mixed_other", "2025–26", "Mixed regions: other-party 67% (P24: was 71%)", 67, _pct(mg[False]), 0.5, "independent")
    add("p20.mixed_co", "2025–26", "… co-partisan 89% (P24: was 90%)", 89, _pct(mg[True]), 0.5, "independent")
    return c


# ------------------------------------------------------------------ neutrality
INTENT = r"(?<![.\w])(favou?r(?:ed|s|ing|itism)?|reward(?:ed|s|ing)?|punish(?:ed|es|ing|ment)?|retaliat\w*|weaponi[sz]\w*|crony\w*|corrupt\w*|bias(?:ed)?|politici[sz]\w*|target(?:ed|s|ing)?|blue states?|red states?)\b"


def neutrality_language() -> pd.DataFrame:
    rows = []
    for f in NEUTRAL_FILES:
        if not f.exists():
            continue
        for i, line in enumerate(f.read_text().splitlines(), 1):
            for mt in re.finditer(INTENT, line, flags=re.IGNORECASE):
                rows.append({"file": str(f.relative_to(ROOT)), "line": i, "word": mt.group(0),
                             "context": line.strip()[max(0, mt.start() - 80): mt.end() + 80]})
    return pd.DataFrame(rows, columns=["file", "line", "word", "context"])


def neutrality_coverage() -> pd.DataFrame:
    """Every by-administration output covers every administration in its window."""
    rows = []
    checks = [("p13_approval_by_admin_ame", "admin", ADMINS), ("p15_ppml_by_admin", "admin", ADMINS),
              ("p17_cox_by_admin", "admin", ADMINS), ("p17_km_admin", "admin", ALL_ADMINS),
              ("p18_rd_by_admin", "admin", ADMINS), ("p19_oat", "admin", ADMINS + ["Pooled"]),
              ("p20_approval", "admin", ["Bush 43", "Obama", "Trump I", "Biden", "Trump II"]),
              ("p20_gov_party", "admin", ALL_ADMINS)]
    for name, col, want in checks:
        got = set(read(name)[col].dropna().unique())
        rows.append({"table": name, "expected": len(want), "missing": ", ".join(sorted(set(want) - got)) or "",
                     "ok": set(want) <= got})
    return pd.DataFrame(rows)


def run() -> dict[str, pd.DataFrame]:
    cl = claims()
    t = pd.DataFrame([{**c.__dict__, "ok": c.ok} for c in cl])
    return {"claims": t, "language": neutrality_language(), "coverage": neutrality_coverage()}


def main() -> None:
    res = run()
    OUT.mkdir(parents=True, exist_ok=True)
    res["claims"].to_csv(OUT / "p24_claims.csv", index=False)
    res["language"].to_csv(OUT / "p24_language.csv", index=False)
    res["coverage"].to_csv(OUT / "p24_coverage.csv", index=False)
    t = res["claims"]
    print(f"{t.ok.sum()} of {len(t)} claims pass ({(t.source == 'independent').sum()} recomputed independently)")
    print(t.loc[~t.ok, ["id", "text", "reported", "recomputed", "tol"]].to_string(index=False))
    print(res["coverage"].to_string(index=False))
    print(res["language"].to_string(index=False))


if __name__ == "__main__":
    main()
