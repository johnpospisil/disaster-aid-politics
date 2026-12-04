"""Robustness suite (P19): rerun the approval, PPML and timing models under alternative choices.

Every alternative is applied to all three models and to every administration, in the same way.

Swing definitions (swing5 is the main one):
- swing3 / swing5 / swing10: |D − R margin| in the previous presidential election < 3 / 5 / 10 points of the
  total vote.
- close8: the National Popular Vote "closely divided" band, a two-party share between 46% and 54% (two-party
  margin < 8 points). NPV and FairVote show that almost all general-election campaign events fall in these
  states (94–100% in 2008–2024).
- avg2: the average D − R margin over the previous two presidential elections is within 5 points.
- flipped: the state's winning party changed at one of the previous two presidential elections.
Cited per-cycle battleground lists (campaign events) were found only for 2016 and 2024. They would cover
requests made under the two Trump administrations alone, so they are not used.

Damage measures (main = NOAA property + crop damage per capita ÷ the statewide indicator):
- property: NOAA property damage only, in the same form as the main measure.
- alt_form: the other functional form. For approval and timing that is log(1 + NOAA damage) and log(state
  population) as separate controls instead of the ratio; for PPML (whose main form is that) it is the ratio.
- counts: no NOAA dollar figures at all, only deaths, counties hit and the number of NOAA events. This guards
  against NOAA under-recording damage (e.g. the 2025 Los Angeles fires at $0).
- FEMA PA obligations: exist only for approved declarations, so they cannot control for damage in the
  approval model and are the outcome of the PPML model. They are used in one timing check: time to approval
  among approved requests, with log(1 + PA per capita ÷ indicator) as the damage control.

Samples:
- no_catastrophes: drop requests for the costliest US disasters since 2004 (data/reference/catastrophes.csv:
  NCEI's costliest tropical cyclones plus the 2025 Los Angeles fires), which are always approved and carry
  outsized PA dollars.
- no_2020: drop requests made in 2020. COVID-19 declarations themselves are already outside every
  damage-controlled sample (NOAA does not record a biological hazard), but 2020 was FEMA's COVID workload year.
  The descriptive by-administration tables, which do include COVID declarations, are also shown without them.

Outputs: one-at-a-time variants (all political variables, pooled and by administration) and a full-factorial
specification curve (swing definition × damage measure × sample) for the swing and co-partisan-governor terms.

Run with `python -m dap.models.robustness`.
"""

from __future__ import annotations

import itertools
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

from dap.build import politics as po
from dap.ingest import elections as el
from dap.models import aid_ppml as pp
from dap.models import approval as ap
from dap.models import timing as tm

ROOT = Path(__file__).resolve().parents[3]
TABLES = ap.TABLES
CATASTROPHES = ROOT / "data" / "reference" / "catastrophes.csv"
POLITICAL = ap.POLITICAL
FOCUS = ["swing", "gov_copartisan"]

SWING_DEFS = {"swing5": "Margin < 5 (main)", "swing3": "Margin < 3", "swing10": "Margin < 10",
              "close8": "Two-party 46–54%", "avg2": "Two-election avg < 5", "flipped": "Flipped in last two"}
DAMAGE_DEFS = {"main": "NOAA property + crops ÷ threshold (main)", "property": "NOAA property only",
               "alt_form": "Other functional form", "counts": "No dollars: deaths, counties, events"}
SAMPLE_DEFS = {"main": "All requests (main)", "no_cat": "Without catastrophes", "no_2020": "Without 2020",
               "no_cat_2020": "Without catastrophes or 2020"}
MODELS = {"approval": "Approval (AME, pts)", "ppml": "PA dollars (PPML, %)", "timing": "Time to decision (HR)"}

COUNTS = ["log_deaths", "log_counties", "log_events"]
DAMAGE_TERMS = {
    "approval": {"main": ap.DAMAGE, "property": ["log_dmg_ratio_prop", "noaa_zero_prop", "log_deaths", "log_counties"],
                 "alt_form": ["log_dmg", "noaa_zero", "log_deaths", "log_counties", "log_pop"], "counts": COUNTS},
    "ppml": {"main": pp.CONTROLS, "property": ["log_dmg_prop", "noaa_zero_prop", "log_deaths", "log_counties", "log_pop"],
             "alt_form": ap.DAMAGE, "counts": [*COUNTS, "log_pop"]},
}
DAMAGE_TERMS["timing"] = DAMAGE_TERMS["approval"]
EXTRA_LABELS = {"log_dmg_ratio_prop": "log(1 + NOAA property damage/capita ÷ threshold)",
                "noaa_zero_prop": "NOAA property damage = $0", "log_dmg": "log(1 + NOAA damage, 2025 $)",
                "log_dmg_prop": "log(1 + NOAA property damage, 2025 $)", "log_pop": "log(state population)",
                "log_events": "log(1 + NOAA events)", "log_pa_ratio": "log(1 + PA/capita ÷ threshold)"}


# ---------------------------------------------------------------- variables
def catastrophe_flag(d: pd.DataFrame) -> pd.Series:
    cat = pd.read_csv(CATASTROPHES)
    name = d.incident_name.str.upper().fillna("")
    yr = d.incident_begin.dt.year
    flag = pd.Series(False, index=d.index)
    for r in cat.itertuples():
        k = name.str.contains(rf"\b{r.name_pattern}\b", regex=True) & (yr == r.year) & (d.hazard_group == r.hazard_group)
        if isinstance(r.state, str):
            k &= d.state == r.state
        flag |= k
    return flag


def prepare(d: pd.DataFrame | None = None) -> pd.DataFrame:
    """The analysis table plus every alternative swing, damage and sample variable."""
    d = pd.read_parquet(po.OUT) if d is None else d.copy()
    m = pd.read_parquet(el.INTERIM / "pres_margins.parquet")[["state", "year", "margin_dr", "dem_two_party", "winner"]]
    for k, lag in (("p1", 0), ("p2", 4), ("p3", 8)):
        x = m.rename(columns={c: f"{c}_{k}" for c in ("margin_dr", "dem_two_party", "winner")})
        d = d.merge(x.assign(prev_election=x.year + lag).drop(columns="year"), on=["state", "prev_election"], how="left")
    ok = d.prev_margin_dr.notna()
    d["close8"] = ((2 * d.dem_two_party_p1 - 100).abs() < 8).where(ok)
    d["avg2"] = (((d.margin_dr_p1 + d.margin_dr_p2) / 2).abs() < 5).where(ok & d.margin_dr_p2.notna())
    d["flipped"] = ((d.winner_p1 != d.winner_p2) | (d.winner_p2 != d.winner_p3)).where(ok & d.winner_p3.notna())
    d["swing5"] = d.swing5.astype("boolean")

    pc = d.noaa_dmg_property_2025 / d.state_pop / d.pc_threshold_2025
    d["log_dmg_ratio_prop"] = np.log1p(pc.clip(lower=0))
    d["noaa_zero_prop"] = (d.noaa_dmg_property_2025.fillna(0) <= 0).astype(int)
    d["log_dmg"] = np.log1p(d.noaa_dmg_2025.clip(lower=0))
    d["log_dmg_ratio"] = np.log1p(d.noaa_ratio_to_threshold.clip(lower=0))
    d["log_dmg_prop"] = np.log1p(d.noaa_dmg_property_2025.clip(lower=0))
    d["log_pop"] = np.log(d.state_pop)
    d["log_events"] = np.log1p(d.noaa_events)
    d["log_pa_ratio"] = np.log1p((d.pa_fed_2025 / d.state_pop / d.pc_threshold_2025).clip(lower=0))
    d["catastrophe"] = catastrophe_flag(d)
    d["req_2020"] = d.request_date.dt.year == 2020
    return d


def variant(d: pd.DataFrame, swing: str = "swing5", sample: str = "main") -> pd.DataFrame:
    v = d.copy()
    v["swing"] = v[swing].astype("boolean")
    if sample in ("no_cat", "no_cat_2020"):
        v = v[~v.catastrophe]
    if sample in ("no_2020", "no_cat_2020"):
        v = v[~v.req_2020]
    return v


# ---------------------------------------------------------------- one model, one specification
def _tidy(t: pd.DataFrame, model: str, est: str, lo: str, hi: str) -> pd.DataFrame:
    return pd.DataFrame({"term": t.index, "est": t[est].to_numpy(), "lo": t[lo].to_numpy(), "hi": t[hi].to_numpy(),
                         "p": t["p"].to_numpy(), "model": model})


def fit(model: str, v: pd.DataFrame, damage: str = "main", admin: str | None = None,
        cut: pd.Timestamp | None = None) -> pd.DataFrame:
    """Political-variable estimates for one model on one specification (pooled, or one administration)."""
    terms = POLITICAL + DAMAGE_TERMS[model][damage]
    fes_pooled, fes_admin = {"approval": (["state", "hazard_group", "admin"], ["region", "hazard_group"]),
                             "ppml": (["state", "hazard_group", "admin"], ["region", "hazard_group"]),
                             "timing": (["admin", "region"], ["region"])}[model]
    fes = fes_admin if admin else fes_pooled
    if model == "approval":
        w = ap.sample(v).dropna(subset=terms)
        w = w[w.admin == admin] if admin else w
        m, _, _ = ap.fit_logit(w, fes, terms)
        t = _tidy(ap.ame_table(m, POLITICAL), model, "ame_pp", "ci_lo_pp", "ci_hi_pp")
        n = int(m.nobs)
    elif model == "ppml":
        w = pp.sample(v).dropna(subset=terms)
        w = w[w.admin == admin] if admin else w
        m, _ = pp.fit_ppml(w, fes, terms)
        t = _tidy(pp.effect_table(m, POLITICAL), model, "pct", "pct_lo", "pct_hi")
        n = int(m.nobs)
    else:
        c = tm.cox_sample(v)
        c = c.dropna(subset=terms)
        c = c[c.admin == admin] if admin else c
        m, _ = tm.fit_cox(c, "decision", fes, terms)
        t = _tidy(tm.hr_table(m, POLITICAL), model, "hr", "hr_lo", "hr_hi")
        n = int(c.request_number.nunique())
    return t.assign(n=n)


def timing_pa_check(d: pd.DataFrame) -> pd.DataFrame:
    """Time to approval among approved requests, with FEMA PA obligations as the damage control."""
    terms = POLITICAL + ["log_pa_ratio", "log_deaths", "log_counties"]
    c = tm.cox_sample(d)
    c = c[(c.approved == 1) & c.pa_fed_2025.notna()].dropna(subset=terms)   # PA recorded (flag not used; P26)
    rows = []
    for dmg, tt in (("NOAA (main)", POLITICAL + ap.DAMAGE), ("FEMA PA obligations", terms)):
        m, _ = tm.fit_cox(c, "approval", ["admin", "region"], tt)
        rows.append(_tidy(tm.hr_table(m, POLITICAL), "timing_approved", "hr", "hr_lo", "hr_hi")
                    .assign(damage=dmg, n=int(c.request_number.nunique())))
    return pd.concat(rows, ignore_index=True)


# ---------------------------------------------------------------- suites
ONE_AT_A_TIME = ([("swing", s, "main", "main") for s in SWING_DEFS]
                 + [("damage", "swing5", g, "main") for g in DAMAGE_DEFS if g != "main"]
                 + [("sample", "swing5", "main", s) for s in SAMPLE_DEFS if s not in ("main", "no_cat_2020")])


def one_at_a_time(d: pd.DataFrame, admins: bool = True) -> pd.DataFrame:
    rows = []
    for dim, sw, dmg, smp in ONE_AT_A_TIME:
        v = variant(d, sw, smp)
        for model in MODELS:
            for a in [None, *(ap.ADMINS if admins else [])]:
                t = fit(model, v, dmg, a)
                rows.append(t.assign(dim=dim, swing_def=sw, damage=dmg, sample=smp, admin=a or "Pooled"))
    out = pd.concat(rows, ignore_index=True)
    # Holm across the 30 political tests (5 variables × 6 administrations) within each model and specification
    k = out.admin != "Pooled"
    for _, g in out[k].groupby(["model", "swing_def", "damage", "sample"]):
        out.loc[g.index, "p_holm"] = multipletests(g.p.fillna(1), method="holm")[1]
    return out


def spec_curve(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for sw, smp in itertools.product(SWING_DEFS, SAMPLE_DEFS):
        v = variant(d, sw, smp)
        for model, dmg in itertools.product(MODELS, DAMAGE_DEFS):
            t = fit(model, v, dmg)
            rows.append(t[t.term.isin(FOCUS)].assign(swing_def=sw, damage=dmg, sample=smp))
    return pd.concat(rows, ignore_index=True)


def covid_descriptive(d: pd.DataFrame) -> pd.DataFrame:
    """Raw approval and median days to decision by administration, with and without COVID-19 declarations."""
    e = tm.episodes(d)
    b = d[(d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal & (d.request_year >= 1980)]
    rows = []
    for lab, keep in (("All requests", lambda x: x), ("Without COVID-19", lambda x: x[~x.covid.astype(bool)])):
        km = tm.km_table(keep(e), "admin", tm.ADMIN_ORDER)[["requests", "median_days", "decided_30d"]]
        appr = keep(b).groupby("admin").approved.agg(["mean", "size"]).reindex(tm.ADMIN_ORDER)
        rows.append(km.assign(approval_rate=appr["mean"], n_all_requests=appr["size"], set=lab))
    return pd.concat(rows).rename_axis("admin").reset_index()


def coverage(d: pd.DataFrame) -> pd.DataFrame:
    """How many main-sample requests each alternative swing definition and sample filter flags."""
    w = ap.sample(variant(d))
    r = {s: [int(w[s].astype(float).sum()), w[s].astype(float).mean()] for s in SWING_DEFS}
    r["catastrophe"] = [int(w.catastrophe.sum()), w.catastrophe.mean()]
    r["req_2020"] = [int(w.req_2020.sum()), w.req_2020.mean()]
    out = pd.DataFrame(r, index=["n", "share"]).T
    corr = w[list(SWING_DEFS)].astype(float).corr()["swing5"]
    out["corr_with_swing5"] = corr
    return out


def run(d: pd.DataFrame | None = None, admins: bool = True, curve: bool = True) -> dict[str, pd.DataFrame]:
    d = prepare(d)
    out = {"coverage": coverage(d), "covid": covid_descriptive(d), "timing_pa": timing_pa_check(d),
           "oat": one_at_a_time(d, admins)}
    if curve:
        out["spec_curve"] = spec_curve(d)
    return out


# ---------------------------------------------------------------- summary
def _fmt(model: str, est: float, lo: float, hi: float, p: float) -> str:
    unit = {"approval": "{:+.1f}", "ppml": "{:+.0f}%", "timing": "{:.2f}"}[model]
    return f"{unit.format(est)} [{unit.format(lo)}, {unit.format(hi)}] p={p:.3f}"


def summarize(res: dict[str, pd.DataFrame]) -> str:
    L = ["P19 robustness suite", "", "Coverage in the main approval sample:", res["coverage"].round(3).to_string(), ""]
    o = res["oat"]
    pooled = o[o.admin == "Pooled"]
    for model, lab in MODELS.items():
        L.append(f"== {lab}: pooled, one change at a time ==")
        for term in POLITICAL:
            L.append(f"  {ap.LABELS[term]}")
            for r in pooled[(pooled.model == model) & (pooled.term == term)].itertuples():
                tag = f"{r.dim}: " + {"swing": SWING_DEFS.get(r.swing_def, ""), "damage": DAMAGE_DEFS.get(r.damage, ""),
                                      "sample": SAMPLE_DEFS.get(r.sample, "")}[r.dim]
                L.append(f"    {tag:<52} {_fmt(model, r.est, r.lo, r.hi, r.p)}  n={r.n}")
        L.append("")
    b = o[o.admin != "Pooled"]
    L.append("== By administration: political estimates with p < 0.05 / Holm p < 0.05, across variants ==")
    for model, label in MODELS.items():
        s = b[b.model == model]
        L.append(f"  {label}: {(s.p < 0.05).sum()} of {s.p.notna().sum()} with p<0.05; "
                 f"{(s.p_holm < 0.05).sum()} survive Holm")
        surv = s[s.p_holm < 0.05].groupby(["admin", "term"]).size()
        for (a, t), k in surv.items():
            n_var = s[(s.admin == a) & (s.term == t)].shape[0]
            L.append(f"    {a:<9} {t:<24} survives Holm in {k} of {n_var} variants")
    L.append("")
    if "spec_curve" in res:
        sc = res["spec_curve"]
        L.append("== Specification curve (swing def × damage × sample) ==")
        for (model, term), g in sc.groupby(["model", "term"]):
            null = 1.0 if model == "timing" else 0.0
            L.append(f"  {MODELS[model]:<24} {term:<15} n_specs={len(g)}  median={g.est.median():+.2f}  "
                     f"range=[{g.est.min():+.2f}, {g.est.max():+.2f}]  share same sign as median="
                     f"{(np.sign(g.est - null) == np.sign(g.est.median() - null)).mean():.0%}  "
                     f"share p<0.05={(g.p < 0.05).mean():.0%}")
        L.append("")
    L.append("== Time to approval among approved requests: NOAA vs FEMA PA damage control ==")
    L.append(res["timing_pa"].round(3).to_string())
    L.append("")
    L.append("== COVID-19 and the descriptive by-administration tables ==")
    L.append(res["covid"].round(3).to_string())
    return "\n".join(L)


def main() -> None:
    warnings.filterwarnings("ignore")
    t0 = time.time()
    res = run()
    TABLES.mkdir(parents=True, exist_ok=True)
    for k, v in res.items():
        v.to_csv(TABLES / f"p19_{k}.csv", index=k == "coverage")
    txt = summarize(res)
    (ROOT / "reports" / "models" / "p19_robustness_output.txt").write_text(txt + "\n")
    print(txt)
    print(f"\n[{time.time() - t0:.0f}s]")


if __name__ == "__main__":
    main()
