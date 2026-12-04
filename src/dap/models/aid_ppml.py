"""Aid amounts (P15): PPML of federal Public Assistance dollars on damage, place and political variables.

Sample: approved major-disaster declarations, 50 states + DC, non-tribal, requested 1999–2026 (PA project
data starts with 1998–99 declarations), PA program declared and PA obligations observed, hazard covered by
NOAA. COVID-19 (biological) declarations are outside NOAA coverage and so excluded.

Outcome: federal share obligated across all PA projects, 2025 dollars (CPI-U).
Model: Poisson pseudo-maximum likelihood (PPML; Santos Silva & Tenreyro 2006), a GLM with log link that
estimates multiplicative effects on dollars without dropping or logging the outcome. Controls:
log(1 + NOAA damage, 2025 $), NOAA-$0 flag, log(1 + deaths), log(1 + counties hit), log state population.
Standard errors clustered by state.

- pooled: state + hazard + administration fixed effects.
- by administration: FEMA-region + hazard fixed effects, one model per administration.
- trim: pooled, without the TRIM_TOP declarations with the most PA dollars. PPML weights observations by
  their dollars, so a handful of catastrophes (Katrina, Sandy, Ida, Harvey...) can drive the estimates.
- log_ols: OLS on log(PA dollars), which weights every declaration equally (a "typical declaration" view).
- mature: pooled, restricted to declarations decided at least two years before the data cut, because PA
  obligations keep accruing for years after a disaster (recent amounts are incomplete).

Effects are reported as % difference in expected PA dollars: 100 × (exp(b) − 1). Associations only.

Run with `python -m dap.models.aid_ppml`.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests

from dap.build import politics as po
from dap.models import approval as ap

TABLES = ap.TABLES
POLITICAL = ap.POLITICAL
CONTROLS = ["log_dmg", "noaa_zero", "log_deaths", "log_counties", "log_pop"]
LABELS = {**ap.LABELS, "log_dmg": "log(1 + NOAA damage, 2025 $)", "log_pop": "log(state population)"}
START_YEAR = 1999
MATURE_YEARS = 2
TRIM_TOP = 10


def sample(d: pd.DataFrame | None = None) -> pd.DataFrame:
    d = pd.read_parquet(po.OUT) if d is None else d
    w = d[(d.request_year >= START_YEAR) & (d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal
          & (d.approved == 1) & d.pa_fed_2025.notna() & d.noaa_hazard_covered].copy()
    # Sample = declarations with PA obligations recorded. FEMA's paProgramDeclared flag is not used: it was false for
    # 68 major disasters with PA obligations in the release data, and FEMA has since corrected some (P26).
    w["pa_musd"] = w.pa_fed_2025 / 1e6
    w["log_dmg"] = np.log1p(w.noaa_dmg_2025.clip(lower=0))
    w["noaa_zero"] = (w.noaa_dmg_2025 <= 0).astype(int)
    w["log_deaths"] = np.log1p(w.noaa_deaths)
    w["log_counties"] = np.log1p(w.noaa_counties)
    w["log_pop"] = np.log(w.state_pop)
    w["sen_on_fema_committee"] = w.sen_on_fema_committee.fillna(False)
    for c in POLITICAL:
        w[c] = w[c].astype(float)
    w["region"] = w.state.map(ap.FEMA_REGION)
    return w.dropna(subset=CONTROLS + POLITICAL + ["pa_musd", "state", "hazard_group", "admin"])


def fit_ppml(w: pd.DataFrame, fes: list[str], terms: list[str] | None = None):
    terms = [t for t in (terms or POLITICAL + CONTROLS) if w[t].nunique() > 1]
    for f in fes:   # singleton FE levels carry no information about the other coefficients
        w = w[w.groupby(f)[f].transform("size") > 1]
    form = "pa_musd ~ " + " + ".join(terms + [f"C({x})" for x in fes])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = smf.glm(form, data=w, family=sm.families.Poisson()).fit(
            cov_type="cluster", cov_kwds={"groups": w.state.astype("category").cat.codes}, maxiter=200)
    return m, w


def effect_table(m, terms: list[str]) -> pd.DataFrame:
    t = [x for x in terms if x in m.params.index]
    ci = m.conf_int().loc[t]
    out = pd.DataFrame({"coef": m.params[t], "se": m.bse[t], "p": m.pvalues[t],
                        "pct": 100 * np.expm1(m.params[t]), "pct_lo": 100 * np.expm1(ci[0]),
                        "pct_hi": 100 * np.expm1(ci[1])})
    out["label"] = out.index.map(LABELS)
    return out


def fit_log_ols(w: pd.DataFrame) -> pd.DataFrame:
    f = "np.log(pa_musd) ~ " + " + ".join(POLITICAL + CONTROLS + ["C(state)", "C(hazard_group)", "C(admin)"])
    m = smf.ols(f, data=w).fit(cov_type="cluster", cov_kwds={"groups": w.state.astype("category").cat.codes})
    return effect_table(m, POLITICAL + CONTROLS).assign(n=int(m.nobs))


def run(d: pd.DataFrame | None = None, cut: pd.Timestamp | None = None) -> dict[str, pd.DataFrame]:
    w = sample(d)
    cut = cut or w.decision_date.max()
    out = {}
    m, used = fit_ppml(w, ["state", "hazard_group", "admin"])
    t = effect_table(m, POLITICAL + CONTROLS)
    t.attrs = {"n": int(m.nobs), "n_sample": len(w), "total_busd": used.pa_musd.sum() / 1e3,
               "median_musd": used.pa_musd.median(), "years": (int(used.request_year.min()),
                                                               int(used.request_year.max()))}
    out["pooled"] = t
    mt, _ = fit_ppml(w.drop(w.nlargest(TRIM_TOP, "pa_musd").index), ["state", "hazard_group", "admin"])
    out["trim"] = effect_table(mt, POLITICAL + CONTROLS).assign(n=int(mt.nobs))
    out["log_ols"] = fit_log_ols(used)
    wm = w[w.decision_date <= cut - pd.DateOffset(years=MATURE_YEARS)]
    mm, _ = fit_ppml(wm, ["state", "hazard_group", "admin"])
    out["mature"] = effect_table(mm, POLITICAL + CONTROLS).assign(n=int(mm.nobs))
    rows = []
    for a in ap.ADMINS:
        wa = w[w.admin == a]
        ma, ua = fit_ppml(wa, ["region", "hazard_group"])
        rows.append(effect_table(ma, POLITICAL + CONTROLS).assign(
            admin=a, n=int(ma.nobs), median_musd=ua.pa_musd.median()))
    b = pd.concat(rows)
    pol = b.index.isin(POLITICAL)
    b.loc[pol, "p_holm"] = multipletests(b.loc[pol, "p"], method="holm")[1]
    b.loc[pol, "q_bh"] = multipletests(b.loc[pol, "p"], method="fdr_bh")[1]
    out["by_admin"] = b
    out["fragility"] = fragility(w, b)
    return out


def fragility(w: pd.DataFrame, by: pd.DataFrame, max_k: int = 10) -> pd.DataFrame:
    """For each administration-level political estimate that survives BH correction, refit after dropping that
    administration's k largest PA declarations (k = 1..max_k) and report the first k at which p >= 0.05."""
    rows = []
    for var, r in by[by.index.isin(POLITICAL) & (by.q_bh < 0.05)].iterrows():
        wa = w[w.admin == r.admin].sort_values("pa_musd", ascending=False)
        k_lost = None
        for k in range(1, max_k + 1):
            m, _ = fit_ppml(wa.iloc[k:], ["region", "hazard_group"])
            t = effect_table(m, [var]).iloc[0]
            if t.p >= 0.05:
                k_lost = k
                break
        rows.append({"admin": r.admin, "var": var, "label": LABELS[var], "pct": r.pct, "q_bh": r.q_bh,
                     "k_to_lose_significance": k_lost, "pct_at_k": t.pct, "p_at_k": t.p,
                     "largest_events": "; ".join(f"{e.state} {e.incident_name.title()} ({e.request_year})"
                                                 for e in wa.head(k_lost or max_k).itertuples())})
    return pd.DataFrame(rows)


def summarize(res: dict[str, pd.DataFrame]) -> str:
    p = res["pooled"]
    a = p.attrs
    lines = [f"POOLED PPML (state + hazard + admin FE), n={a['n']} of {a['n_sample']}, requested {a['years']}, "
             f"total PA ${a['total_busd']:,.1f} bn (2025 $), median ${a['median_musd']:.1f} M",
             p[["label", "pct", "pct_lo", "pct_hi", "p"]].round(3).to_string(),
             f"\nWITHOUT THE {TRIM_TOP} LARGEST PA DECLARATIONS, n={res['trim'].n.iloc[0]}:",
             res["trim"][["pct", "pct_lo", "pct_hi", "p"]].round(3).to_string(),
             "\nOLS ON log(PA $) (equal weight per declaration):",
             res["log_ols"][["pct", "pct_lo", "pct_hi", "p"]].round(3).to_string(),
             f"\nMATURE (decided ≥{MATURE_YEARS} years before cut), n={res['mature'].n.iloc[0]}:",
             res["mature"][["pct", "pct_lo", "pct_hi", "p"]].round(3).to_string(),
             "\nBY ADMINISTRATION (region + hazard FE), political effects (% difference in PA $):"]
    b = res["by_admin"]
    piv = b.loc[b.index.isin(POLITICAL)].reset_index().pivot(index="index", columns="admin", values="pct")
    lines.append(piv[ap.ADMINS].round(1).to_string())
    lines.append("n: " + str(b.groupby("admin").n.first()[ap.ADMINS].to_dict()))
    sig = b.loc[b.index.isin(POLITICAL) & (b.p < 0.05)]
    k = int(b.index.isin(POLITICAL).sum())
    lines.append(f"political tests by administration: {k}; p<0.05: {len(sig)} (~{0.05 * k:.1f} expected by chance)")
    if len(sig):
        lines.append(sig[["admin", "label", "pct", "p", "p_holm", "q_bh"]].round(3).to_string())
    lines.append("\nFRAGILITY of estimates surviving BH (drop the administration's k largest PA declarations):")
    lines.append(res["fragility"].round(3).to_string())
    return "\n".join(lines)


def main() -> None:
    res = run()
    TABLES.mkdir(parents=True, exist_ok=True)
    res["pooled"].to_csv(TABLES / "p15_ppml_pooled.csv")
    res["trim"].to_csv(TABLES / "p15_ppml_trim.csv")
    res["log_ols"].to_csv(TABLES / "p15_log_ols.csv")
    res["fragility"].to_csv(TABLES / "p15_ppml_fragility.csv", index=False)
    res["mature"].to_csv(TABLES / "p15_ppml_mature.csv")
    res["by_admin"].to_csv(TABLES / "p15_ppml_by_admin.csv")
    print(summarize(res))


if __name__ == "__main__":
    main()
