"""Approval models (P13): logit of approval on damage, hazard, place and political variables.

Sample (main): major-disaster requests, 50 states + DC, non-tribal, requested 1996+, hazard covered by
NOAA (so a damage measure exists). Standard errors are clustered by state.

Specifications
- pooled: state FE + hazard FE + administration FE + damage controls + political variables.
- lpm: the same as a linear probability model (robustness to logit incidental-parameter issues).
- by administration: FEMA-region FE (too few requests per state within one administration) + hazard
  FE + damage controls + political variables, estimated separately for each administration.

Fixed-effect levels with no variation in the outcome (e.g. a state whose requests were all approved)
carry no information in a FE logit and cause perfect separation; they are dropped before estimation
and the number dropped is reported (as fixest does).

Effects are average marginal effects (AME) in percentage points of approval probability. These are
associations conditional on the controls, not causal effects.

Run with `python -m dap.models.approval`.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests

from dap.build import politics as po

ROOT = Path(__file__).resolve().parents[3]
TABLES = ROOT / "reports" / "tables"

POLITICAL = ["swing", "gov_copartisan", "state_won_by_pres_party", "sen_on_fema_committee", "pres_election_year"]
DAMAGE = ["log_dmg_ratio", "noaa_zero", "log_deaths", "log_counties"]
LABELS = {
    "swing": "Swing state (margin < 5 pts)", "gov_copartisan": "Governor in president's party",
    "state_won_by_pres_party": "State voted for president's party",
    "sen_on_fema_committee": "Senator on a FEMA committee", "pres_election_year": "Presidential election year",
    "log_dmg_ratio": "log(1 + NOAA damage/capita ÷ threshold)", "noaa_zero": "NOAA damage = $0",
    "log_deaths": "log(1 + deaths)", "log_counties": "log(1 + counties hit)",
}
ADMINS = ["Clinton", "Bush 43", "Obama", "Trump I", "Biden", "Trump II"]
FEMA_REGION = {
    **dict.fromkeys(["CT", "ME", "MA", "NH", "RI", "VT"], 1), **dict.fromkeys(["NJ", "NY"], 2),
    **dict.fromkeys(["DE", "DC", "MD", "PA", "VA", "WV"], 3),
    **dict.fromkeys(["AL", "FL", "GA", "KY", "MS", "NC", "SC", "TN"], 4),
    **dict.fromkeys(["IL", "IN", "MI", "MN", "OH", "WI"], 5), **dict.fromkeys(["AR", "LA", "NM", "OK", "TX"], 6),
    **dict.fromkeys(["IA", "KS", "MO", "NE"], 7), **dict.fromkeys(["CO", "MT", "ND", "SD", "UT", "WY"], 8),
    **dict.fromkeys(["AZ", "CA", "HI", "NV"], 9), **dict.fromkeys(["AK", "ID", "OR", "WA"], 10),
}


def sample(d: pd.DataFrame | None = None) -> pd.DataFrame:
    d = pd.read_parquet(po.OUT) if d is None else d
    w = d[(d.request_year >= 1996) & (d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal
          & d.noaa_hazard_covered].copy()
    w["log_dmg_ratio"] = np.log1p(w.noaa_ratio_to_threshold.clip(lower=0))
    w["noaa_zero"] = (w.noaa_dmg_2025 <= 0).astype(int)
    w["log_deaths"] = np.log1p(w.noaa_deaths)
    w["log_counties"] = np.log1p(w.noaa_counties)
    w["sen_on_fema_committee"] = w.sen_on_fema_committee.fillna(False)   # DC has no senators
    for c in POLITICAL:
        w[c] = w[c].astype(float)
    w["region"] = w.state.map(FEMA_REGION)
    return w.dropna(subset=DAMAGE + POLITICAL + ["approved", "state", "hazard_group", "admin"])


def drop_no_variation(w: pd.DataFrame, fes: list[str], y: str = "approved") -> tuple[pd.DataFrame, dict]:
    """Iteratively drop FE levels whose observations all share the same outcome."""
    dropped = {f: [] for f in fes}
    while True:
        changed = False
        for f in fes:
            v = w.groupby(f)[y].agg(["min", "max"])
            bad = v.index[v["min"] == v["max"]]
            if len(bad):
                dropped[f] += list(bad)
                w = w[~w[f].isin(bad)]
                changed = True
        if not changed:
            return w, dropped


def fit_logit(w: pd.DataFrame, fes: list[str], terms: list[str] | None = None):
    terms = terms or POLITICAL + DAMAGE
    w, dropped = drop_no_variation(w, fes)
    terms = [t for t in terms if w[t].nunique() > 1]   # e.g. no presidential election year under Trump II
    f = "approved ~ " + " + ".join(terms + [f"C({x})" for x in fes])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = smf.logit(f, data=w).fit(disp=False, maxiter=200, method="bfgs",
                                     cov_type="cluster", cov_kwds={"groups": w.state.astype("category").cat.codes})
        m = smf.logit(f, data=w).fit(disp=False, maxiter=200, start_params=m.params, method="newton",
                                     cov_type="cluster", cov_kwds={"groups": w.state.astype("category").cat.codes})
    return m, w, dropped


def ame_table(m, terms: list[str]) -> pd.DataFrame:
    """Average marginal effects (percentage points) with clustered delta-method CIs."""
    me = m.get_margeff(at="overall", method="dydx", dummy=True).summary_frame()
    me = me.loc[[t for t in terms if t in me.index]]
    out = pd.DataFrame({"ame_pp": me["dy/dx"] * 100, "se_pp": me["Std. Err."] * 100,
                        "ci_lo_pp": me["Conf. Int. Low"] * 100, "ci_hi_pp": me["Cont. Int. Hi."] * 100,
                        "p": me["Pr(>|z|)"]})
    out["coef_logodds"] = m.params.reindex(out.index)
    out["label"] = out.index.map(LABELS)
    return out


def fit_lpm(w: pd.DataFrame) -> pd.DataFrame:
    f = "approved ~ " + " + ".join(POLITICAL + DAMAGE + ["C(state)", "C(hazard_group)", "C(admin)"])
    m = smf.ols(f, data=w).fit(cov_type="cluster", cov_kwds={"groups": w.state.astype("category").cat.codes})
    ci = m.conf_int()
    t = POLITICAL + DAMAGE
    return pd.DataFrame({"ame_pp": m.params[t] * 100, "se_pp": m.bse[t] * 100, "ci_lo_pp": ci.loc[t, 0] * 100,
                         "ci_hi_pp": ci.loc[t, 1] * 100, "p": m.pvalues[t], "label": [LABELS[x] for x in t]})


def run(d: pd.DataFrame | None = None) -> dict[str, pd.DataFrame]:
    w = sample(d)
    out = {}
    m, used, dropped = fit_logit(w, ["state", "hazard_group", "admin"])
    t = ame_table(m, POLITICAL + DAMAGE)
    t.attrs = {"n": int(m.nobs), "n_sample": len(w), "dropped": dropped, "pseudo_r2": m.prsquared,
               "approval_rate": used.approved.mean()}
    out["pooled"] = t
    lpm = fit_lpm(w)
    out["lpm"] = lpm
    rows = []
    for a in ADMINS:
        wa = w[w.admin == a]
        ma, ua, _ = fit_logit(wa, ["region", "hazard_group"])
        ta = ame_table(ma, POLITICAL + DAMAGE).assign(admin=a, n=int(ma.nobs), approval_rate=ua.approved.mean())
        rows.append(ta)
    b = pd.concat(rows)
    pol = b.index.isin(POLITICAL)
    b.loc[pol, "p_holm"] = multipletests(b.loc[pol, "p"], method="holm")[1]
    b.loc[pol, "q_bh"] = multipletests(b.loc[pol, "p"], method="fdr_bh")[1]
    out["by_admin"] = b
    return out


def predicted_curves(m, used: pd.DataFrame, var: str, ratios: np.ndarray, draws: int = 1000,
                     seed: int = 28) -> pd.DataFrame:
    """Average predicted approval probability as damage varies, with `var` set to 0 and to 1 for everyone.

    For each damage ratio r (NOAA damage per capita ÷ FEMA threshold) every request in the estimation sample
    gets log_dmg_ratio = log(1 + r), noaa_zero = (r == 0) and `var` = 0 or 1; all other covariates and fixed
    effects keep their observed values, and the predicted probabilities are averaged. 95% bands come from
    `draws` parameter draws from the clustered covariance matrix (percentile intervals).
    """
    from patsy import dmatrix

    rng = np.random.default_rng(seed)
    beta = rng.multivariate_normal(m.params.to_numpy(), m.cov_params().to_numpy(), size=draws).T
    beta = np.column_stack([m.params.to_numpy(), beta])          # column 0 = point estimate
    rhs = m.model.formula.split("~", 1)[1]
    rows = []
    for g in (0, 1):
        for r in ratios:
            x = used.copy()
            x["log_dmg_ratio"] = np.log1p(r)
            x["noaa_zero"] = int(r == 0)
            x[var] = float(g)
            X = dmatrix(rhs, x, return_type="dataframe")
            if list(X.columns) != list(m.params.index):
                raise ValueError("design matrix does not match the fitted model")
            p = 1 / (1 + np.exp(-(X.to_numpy() @ beta)))
            avg = p.mean(axis=0)
            rows.append({"var": var, "group": g, "ratio": r, "p": avg[0],
                         "lo": np.quantile(avg[1:], 0.025), "hi": np.quantile(avg[1:], 0.975)})
    return pd.DataFrame(rows)


def adjusted_by_admin(m, used: pd.DataFrame, draws: int = 1000, seed: int = 28) -> pd.DataFrame:
    """Damage-adjusted approval rate per administration: the average predicted probability if every request in
    the pooled estimation sample had been decided under that administration (all other covariates and fixed
    effects at observed values). 95% intervals from parameter draws (clustered covariance)."""
    from patsy import build_design_matrices, dmatrix

    rng = np.random.default_rng(seed)
    beta = rng.multivariate_normal(m.params.to_numpy(), m.cov_params().to_numpy(), size=draws).T
    beta = np.column_stack([m.params.to_numpy(), beta])
    di = dmatrix(m.model.formula.split("~", 1)[1], used).design_info
    if list(di.column_names) != list(m.params.index):
        raise ValueError("design matrix does not match the fitted model")
    rows = []
    for a in ADMINS:
        (X,) = build_design_matrices([di], used.assign(admin=a))
        avg = (1 / (1 + np.exp(-(np.asarray(X) @ beta)))).mean(axis=0)
        rows.append({"admin": a, "p": avg[0], "lo": np.quantile(avg[1:], 0.025), "hi": np.quantile(avg[1:], 0.975),
                     "observed": used.loc[used.admin == a, "approved"].mean(), "n": int((used.admin == a).sum())})
    return pd.DataFrame(rows).set_index("admin")


def observed_bins(used: pd.DataFrame, var: str, edges: np.ndarray) -> pd.DataFrame:
    """Raw approval rate by damage-ratio bin and group (context points for the hero chart)."""
    x = used.assign(bin=pd.cut(used.noaa_ratio_to_threshold, edges, include_lowest=True))
    g = x.groupby([var, "bin"], observed=True).agg(rate=("approved", "mean"), n=("approved", "size"),
                                                    ratio=("noaa_ratio_to_threshold", "median")).reset_index()
    return g.rename(columns={var: "group"}).assign(var=var)


def summarize(res: dict[str, pd.DataFrame]) -> str:
    p = res["pooled"]
    a = p.attrs
    lines = [f"POOLED logit (state + hazard + admin FE), n={a['n']} of {a['n_sample']} "
             f"(dropped FE levels with no variation: { {k: v for k, v in a['dropped'].items() if v} }), "
             f"pseudo-R2={a['pseudo_r2']:.3f}, approval {a['approval_rate']:.1%}",
             p[["label", "ame_pp", "ci_lo_pp", "ci_hi_pp", "p"]].round(3).to_string(),
             "\nLPM (same FE):", res["lpm"][["ame_pp", "ci_lo_pp", "ci_hi_pp", "p"]].round(3).to_string(),
             "\nBY ADMINISTRATION (region + hazard FE), political AMEs (pp):"]
    b = res["by_admin"]
    piv = b.loc[b.index.isin(POLITICAL)].reset_index().pivot(index="index", columns="admin", values="ame_pp")
    lines.append(piv[ADMINS].round(1).to_string())
    lines.append("n: " + str(b.groupby("admin").n.first()[ADMINS].to_dict()))
    sig = b.loc[b.index.isin(POLITICAL) & (b.p < 0.05)]
    k = int(b.index.isin(POLITICAL).sum())
    lines.append(f"political tests by administration: {k}; p<0.05: {len(sig)} (~{0.05 * k:.1f} expected by chance)")
    if len(sig):
        lines.append(sig[["admin", "label", "ame_pp", "p", "p_holm", "q_bh"]].round(3).to_string())
    return "\n".join(lines)


def main() -> None:
    res = run()
    TABLES.mkdir(parents=True, exist_ok=True)
    res["pooled"].to_csv(TABLES / "p13_approval_pooled_ame.csv")
    res["lpm"].to_csv(TABLES / "p13_approval_lpm.csv")
    res["by_admin"].to_csv(TABLES / "p13_approval_by_admin_ame.csv")
    w = sample()
    m, used, _ = fit_logit(w, ["state", "hazard_group", "admin"])
    adjusted_by_admin(m, used).to_csv(TABLES / "p13_adjusted_approval.csv")
    print(summarize(res))


if __name__ == "__main__":
    main()
