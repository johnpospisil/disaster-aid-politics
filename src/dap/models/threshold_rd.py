"""Threshold regression discontinuity (P18): does approval jump where NOAA damage per capita crosses FEMA's
statewide per-capita indicator, and do political variables shift approval near that line?

Sample: the P13 main approval sample (major-disaster requests, 50 states + DC, non-tribal, requested 1996–2026,
NOAA-covered hazards) with positive NOAA damage, so the log ratio exists (211 requests with NOAA $0 drop out).
Running variable: r = log(NOAA damage per capita ÷ statewide indicator for the fiscal year); cutoff r = 0 (1×).

Caveat that frames every result: FEMA applies the indicator to its own preliminary damage assessment of
PA-eligible costs, not to NOAA's damage estimate, and treats it as one factor among several. NOAA damage is a
noisy proxy for FEMA's number, so this is a "proxy RD": a jump at r = 0 means approval rises where a public
damage measure crosses the published line, and noise in the proxy blurs (attenuates) any true jump. Because no
one can sort requests around a NOAA-based line, manipulation is not expected; the density test checks it.

Estimation
- Main: rdrobust local-linear sharp RD, triangular kernel, MSE-optimal bandwidth, SEs clustered by state;
  conventional and robust bias-corrected inference (Calonico, Cattaneo & Titiunik 2014).
- Density: rddensity (Cattaneo, Jansson & Ma 2020), the modern version of the McCrary test.
- Placebo cutoffs at 0.25×, 0.5×, 2× and 4×, each using only data on its own side of the true cutoff.
- Covariate balance: the same RD with deaths, counties and each political variable as the outcome.
- Sensitivity: half and double bandwidth, quadratic fit, uniform kernel, donut (drop |r| < 0.1).
- Politics near the threshold: (a) separate RD jumps for each group of a political variable and their
  difference; (b) a local linear probability model within the main bandwidth (triangular weights, clustered
  by state): approved ~ above + r + above·r + V + V·above, giving the political gap just below and just above.
- By administration: the jump with the pooled bandwidth held fixed.

Associations only. Run with `python -m dap.models.threshold_rd`.
"""

from __future__ import annotations

import contextlib
import io
import warnings

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from rddensity import rddensity
from rdrobust import rdrobust
from scipy.stats import norm
from statsmodels.stats.multitest import multipletests

from dap.models import approval as ap

TABLES = ap.TABLES
POLITICAL = ap.POLITICAL
LABELS = ap.LABELS
PLACEBO_RATIOS = (0.25, 0.5, 2.0, 4.0)
BALANCE = ["log_deaths", "log_counties", *POLITICAL]
DONUT = 0.1


def sample(d: pd.DataFrame | None = None) -> pd.DataFrame:
    w = ap.sample(d)
    w = w[w.noaa_ratio_to_threshold > 0].copy()
    w["r"] = np.log(w.noaa_ratio_to_threshold)
    w["above"] = (w.r >= 0).astype(float)
    w["cl"] = w.state.astype("category").cat.codes
    return w


def rd(w: pd.DataFrame, y: str = "approved", c: float = 0.0, **kw) -> dict:
    """rdrobust wrapper returning a flat dict (silences its printing and warnings)."""
    with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()):
        warnings.simplefilter("ignore")
        m = rdrobust(w[y].to_numpy(dtype=float), w.r.to_numpy(), c=c, cluster=w.cl.to_numpy(), **kw)
    return {"coef": m.coef.iloc[0, 0], "se": m.se.iloc[0, 0], "p": m.pv.iloc[0, 0],
            "ci_lo": m.ci.iloc[0, 0], "ci_hi": m.ci.iloc[0, 1],
            "coef_bc": m.coef.iloc[1, 0], "p_robust": m.pv.iloc[2, 0],
            "rb_lo": m.ci.iloc[2, 0], "rb_hi": m.ci.iloc[2, 1],
            "h": m.bws.iloc[0, 0], "b": m.bws.iloc[1, 0], "n_left": int(m.N_h[0]), "n_right": int(m.N_h[1])}


def density_test(w: pd.DataFrame) -> dict:
    with warnings.catch_warnings(), contextlib.redirect_stdout(io.StringIO()):
        warnings.simplefilter("ignore")
        t = rddensity(w.r.to_numpy(), c=0)
    return {"t": float(t.test["t_jk"]), "p": float(t.test["p_jk"]), "h_left": float(t.h["left"]),
            "h_right": float(t.h["right"])}


def placebos(w: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for ratio in PLACEBO_RATIOS:
        c = np.log(ratio)
        side = w[w.r < 0] if c < 0 else w[w.r >= 0]
        rows.append({"cutoff_ratio": ratio, **rd(side, c=c)})
    return pd.DataFrame(rows)


def balance(w: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame([{"var": v, "label": LABELS[v], **rd(w, y=v)} for v in BALANCE]).set_index("var")


def sensitivity(w: pd.DataFrame, h: float) -> pd.DataFrame:
    specs = {"main (MSE-optimal h)": {}, "half bandwidth": {"h": h / 2}, "double bandwidth": {"h": h * 2},
             "quadratic (p = 2)": {"p": 2}, "uniform kernel": {"kernel": "uniform"}}
    rows = [{"spec": k, **rd(w, **v)} for k, v in specs.items()]
    rows.append({"spec": f"donut (drop |log ratio| < {DONUT})", **rd(w[w.r.abs() >= DONUT])})
    return pd.DataFrame(rows).set_index("spec")


def by_group(w: pd.DataFrame, h: float) -> pd.DataFrame:
    """Jump for each group of each political variable at the pooled bandwidth, and the difference."""
    rows = []
    for v in POLITICAL:
        g = {k: rd(w[w[v] == k], h=h) for k in (0.0, 1.0)}
        diff = g[1.0]["coef"] - g[0.0]["coef"]
        se = np.hypot(g[1.0]["se"], g[0.0]["se"])
        rows.append({"var": v, "label": LABELS[v], "jump_0": g[0.0]["coef"], "se_0": g[0.0]["se"],
                     "n_0": g[0.0]["n_left"] + g[0.0]["n_right"], "jump_1": g[1.0]["coef"], "se_1": g[1.0]["se"],
                     "n_1": g[1.0]["n_left"] + g[1.0]["n_right"], "diff": diff, "diff_se": se,
                     "diff_p": 2 * norm.sf(abs(diff / se))})
    return pd.DataFrame(rows).set_index("var")


def local_lpm(w: pd.DataFrame, h: float) -> pd.DataFrame:
    """Political gap in approval just below and just above the threshold, within bandwidth h."""
    x = w[w.r.abs() <= h].assign(k=lambda t: 1 - t.r.abs() / h)
    rows = []
    for v in POLITICAL:
        f = f"approved ~ above * r + {v} + {v}:above"
        m = smf.wls(f, data=x, weights=x.k).fit(cov_type="cluster", cov_kwds={"groups": x.cl})
        below, inter = m.params[v], m.params[f"{v}:above"]
        cov = m.cov_params()
        se_above = np.sqrt(cov.loc[v, v] + cov.loc[f"{v}:above", f"{v}:above"] + 2 * cov.loc[v, f"{v}:above"])
        rows.append({"var": v, "label": LABELS[v], "gap_below_pp": 100 * below, "se_below_pp": 100 * m.bse[v],
                     "p_below": m.pvalues[v], "gap_above_pp": 100 * (below + inter), "se_above_pp": 100 * se_above,
                     "p_above": 2 * norm.sf(abs((below + inter) / se_above)), "diff_pp": 100 * inter,
                     "p_diff": m.pvalues[f"{v}:above"], "n": int(m.nobs)})
    return pd.DataFrame(rows).set_index("var")


def by_admin(w: pd.DataFrame, h: float) -> pd.DataFrame:
    rows = []
    for a in ap.ADMINS:
        wa = w[w.admin == a]
        rows.append({"admin": a, "n_sample": len(wa), **rd(wa, h=h)})
    b = pd.DataFrame(rows).set_index("admin")
    b["p_holm"] = multipletests(b.p, method="holm")[1]
    return b


def fit_curve(w: pd.DataFrame, h: float, side: str, grid: np.ndarray) -> pd.DataFrame:
    """Triangular-weighted local linear fit on one side of the cutoff, with clustered 95% bands (for plots)."""
    x = w[(w.r >= 0) & (w.r <= h)] if side == "right" else w[(w.r < 0) & (w.r >= -h)]
    x = x.assign(k=1 - x.r.abs() / h)
    m = smf.wls("approved ~ r", data=x, weights=x.k).fit(cov_type="cluster", cov_kwds={"groups": x.cl})
    p = m.get_prediction(pd.DataFrame({"r": grid})).summary_frame()
    return pd.DataFrame({"r": grid, "fit": p["mean"], "lo": p["mean_ci_lower"], "hi": p["mean_ci_upper"]})


def bins(w: pd.DataFrame, width: float = 0.5, lim: float = 5.0) -> pd.DataFrame:
    edges = np.arange(-lim, lim + width, width)
    b = pd.cut(w.r, edges, right=False)
    g = w.groupby(b, observed=True).agg(rate=("approved", "mean"), n=("approved", "size"), r=("r", "mean"))
    g["mid"] = [i.mid for i in g.index]
    return g.reset_index(drop=True)


def run(d: pd.DataFrame | None = None) -> dict[str, pd.DataFrame | dict]:
    w = sample(d)
    main = rd(w)
    h = main["h"]
    out = {"main": pd.DataFrame([main], index=["approved"]), "density": density_test(w)}
    out["main"].attrs = {"n": len(w), "n_zero_dropped": int((ap.sample(d).noaa_ratio_to_threshold <= 0).sum()),
                         "rate_below": w.loc[(w.r < 0) & (w.r >= -h), "approved"].mean(),
                         "rate_above": w.loc[(w.r >= 0) & (w.r <= h), "approved"].mean()}
    out["placebo"] = placebos(w)
    out["balance"] = balance(w)
    out["sensitivity"] = sensitivity(w, h)
    out["by_group"] = by_group(w, h)
    out["local_lpm"] = local_lpm(w, h)
    out["by_admin"] = by_admin(w, h)
    return out


def summarize(res: dict) -> str:
    m = res["main"]
    a = m.attrs
    r = m.iloc[0]
    dn = res["density"]
    cols = ["coef", "se", "p", "coef_bc", "p_robust", "rb_lo", "rb_hi", "h", "n_left", "n_right"]
    lines = [f"SAMPLE: {a['n']} requests with NOAA damage > 0 ({a['n_zero_dropped']} with $0 dropped), 1996–2026",
             f"MAIN RD (log ratio, cutoff 1×): jump {100 * r.coef:+.1f} pp (SE {100 * r.se:.1f}, p={r.p:.3f}); "
             f"robust bias-corrected {100 * r.coef_bc:+.1f} pp, 95% CI {100 * r.rb_lo:+.1f} to {100 * r.rb_hi:+.1f}, "
             f"p={r.p_robust:.3f}; h={r.h:.2f} log units ({np.exp(-r.h):.2f}× to {np.exp(r.h):.1f}×), "
             f"n={int(r.n_left)}+{int(r.n_right)}; raw approval within h: {a['rate_below']:.1%} below, {a['rate_above']:.1%} above",
             f"DENSITY (rddensity): t={dn['t']:.2f}, p={dn['p']:.3f}",
             "\nPLACEBO CUTOFFS (own side of the true cutoff only):",
             res["placebo"][["cutoff_ratio", *cols]].round(3).to_string(index=False),
             "\nCOVARIATE BALANCE AT THE CUTOFF:", res["balance"][["label", *cols]].round(3).to_string(),
             "\nSENSITIVITY:", res["sensitivity"][cols].round(3).to_string(),
             "\nJUMP BY POLITICAL GROUP (pooled bandwidth):",
             res["by_group"][["label", "jump_0", "se_0", "n_0", "jump_1", "se_1", "n_1", "diff", "diff_p"]
                             ].round(3).to_string(),
             "\nPOLITICAL GAP NEAR THE THRESHOLD (local LPM within h, pp):",
             res["local_lpm"][["label", "gap_below_pp", "p_below", "gap_above_pp", "p_above", "diff_pp", "p_diff",
                               "n"]].round(3).to_string(),
             "\nJUMP BY ADMINISTRATION (pooled bandwidth):",
             res["by_admin"][["n_sample", "coef", "se", "p", "p_holm", "p_robust", "n_left", "n_right"]].round(3).to_string()]
    return "\n".join(lines)


def main() -> None:
    res = run()
    TABLES.mkdir(parents=True, exist_ok=True)
    for k in ("main", "placebo", "balance", "sensitivity", "by_group", "local_lpm", "by_admin"):
        res[k].to_csv(TABLES / f"p18_rd_{k}.csv")
    pd.DataFrame([res["density"]]).to_csv(TABLES / "p18_rd_density.csv", index=False)
    print(summarize(res))


if __name__ == "__main__":
    main()
