"""2025–26 compared with the historical model (P20), alongside the same check for earlier administrations.

Question: are approval rates and decision times for requests made under the second Trump administration what
the historical model would predict from the requests' damage, hazard, place and politics?

Design (applied identically to every administration that starts inside the 1996–2026 window):
- Opening window: requests made in an administration's first WINDOW_DAYS days (20 Jan to 10 Apr of the following
  year, about 14.7 months). That is the longest stretch of Trump II that the 180-day timing horizon can observe
  (the last request date with full follow-up is 10 Apr 2026), so every administration is compared over the same
  length of time.
- Training data: everything decided before that inauguration (from 1996).
- Expected = the training model's prediction for the window's requests if the new administration had behaved
  like its predecessor (the predecessor's administration effect). As a check, the prediction is repeated with
  each earlier administration's effect and the range is reported.
- Intervals: 95% prediction intervals that combine parameter uncertainty (draws from the state-clustered
  covariance) with outcome noise (each request's approval or decision time is simulated).

Approval model: the P13 logit with FEMA-region (not state) fixed effects, because early training windows are too
short for state effects. Hazard and region levels whose training requests were all approved (or all denied) are
predicted at that observed rate.

Timing model: the P17 cause-specific Cox model of time to any decision (strata by hazard, region and
administration indicators, 180-day horizon), trained on the episodes that waited under earlier administrations.

Also: raw approval by governor party for every administration (to set reported partisan gaps against history),
and the window's denials that the model considered most likely to be approved.

Run with `python -m dap.models.expected`.
"""

from __future__ import annotations

import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter
from patsy import build_design_matrices, dmatrix

from dap.build import politics as po
from dap.ingest import elections as el
from dap.models import approval as ap
from dap.models import timing as tm

ROOT = Path(__file__).resolve().parents[3]
TABLES = ap.TABLES
WINDOW_DAYS = 445            # 20 Jan → 10 Apr of the following year
COHORTS = ["Bush 43", "Obama", "Trump I", "Biden", "Trump II"]   # administrations that start after 1996
DRAWS = 2000
SEED = 28
TERMS = ap.POLITICAL + ap.DAMAGE
FES = ["region", "hazard_group", "admin"]


def inaugurations() -> pd.Series:
    p = el.presidents()
    s = pd.Series(p.start.to_numpy(), index=p.president.map(po.ADMIN_SHORT).to_numpy())
    return s[~s.index.duplicated()]


def window(admin: str, cut: pd.Timestamp) -> tuple[pd.Timestamp, pd.Timestamp]:
    start = inaugurations()[admin]
    return start, min(start + pd.Timedelta(days=WINDOW_DAYS), cut - pd.Timedelta(days=tm.HORIZON))


# ---------------------------------------------------------------- approval
def approval_expected(w: pd.DataFrame, admin: str, cut: pd.Timestamp, draws: int = DRAWS,
                      seed: int = SEED) -> tuple[dict, pd.DataFrame]:
    start, end = window(admin, cut)
    train = w[w.decision_date < start]
    coh = w[(w.request_date >= start) & (w.request_date <= end) & (w.admin == admin)].copy()
    prior = [a for a in ap.ADMINS if a in set(train.admin)]
    pred_admin = prior[-1]
    m, used, _ = ap.fit_logit(train, FES, TERMS)
    di = dmatrix(m.model.formula.split("~", 1)[1], used).design_info
    if list(di.column_names) != list(m.params.index):
        raise ValueError("design matrix does not match the fitted model")
    ok = np.ones(len(coh), bool)
    for f in ("region", "hazard_group"):
        ok &= coh[f].isin(set(used[f])).to_numpy()
    rng = np.random.default_rng(seed)
    beta = rng.multivariate_normal(m.params.to_numpy(), m.cov_params().to_numpy(), size=draws)

    def probs(a: str, b: np.ndarray) -> np.ndarray:
        x = np.asarray(build_design_matrices([di], coh[ok].assign(admin=a))[0])
        return 1 / (1 + np.exp(-(x @ b.T)))           # n × draws (or n × 1)

    # levels dropped for having no variation in training: predict at their observed training rate
    rate = pd.Series(np.nan, index=coh.index)
    for f in ("hazard_group", "region"):
        r = train.groupby(f).approved.mean()
        miss = rate.isna() & ~coh[f].isin(set(used[f]))
        rate[miss] = coh.loc[miss, f].map(r)
    rate = rate.fillna(train.approved.mean()).to_numpy()

    p_draw = np.tile(rate[:, None], (1, draws)).astype(float)
    p_draw[ok] = probs(pred_admin, beta)
    p_hat = rate.copy()
    p_hat[ok] = probs(pred_admin, m.params.to_numpy()[None, :])[:, 0]
    y_sim = rng.random(p_draw.shape) < p_draw
    sim = y_sim.mean(axis=0)
    by_prior = {a: float(np.r_[rate[~ok], probs(a, m.params.to_numpy()[None, :])[:, 0]].mean()) for a in prior}
    coh["p_expected"] = p_hat
    res = {"admin": admin, "start": start.date(), "end": end.date(), "n": len(coh), "n_train": int(m.nobs),
           "predecessor": pred_admin, "observed": coh.approved.mean(), "denied": int((coh.approved == 0).sum()),
           "expected": p_hat.mean(), "lo": np.quantile(sim, 0.025), "hi": np.quantile(sim, 0.975),
           "p_le_observed": float((sim <= coh.approved.mean()).mean()),
           "expected_denials": float((1 - p_hat).sum()), "prior_min": min(by_prior.values()),
           "prior_max": max(by_prior.values()), "n_level_rate": int((~ok).sum())}
    for k, lab in ((1.0, "copartisan"), (0.0, "other")):
        g = (coh.gov_copartisan == k).to_numpy()
        sg = y_sim[g].mean(axis=0)
        res |= {f"{lab}_n": int(g.sum()), f"{lab}_observed": coh.approved[g].mean(), f"{lab}_expected": p_hat[g].mean(),
                f"{lab}_lo": np.quantile(sg, 0.025), f"{lab}_hi": np.quantile(sg, 0.975),
                f"{lab}_p_le_observed": float((sg <= coh.approved[g].mean()).mean())}
    return res, coh


# ---------------------------------------------------------------- timing
def _km(stop: pd.Series, event: pd.Series) -> tuple[float, float]:
    km = KaplanMeierFitter().fit(stop, event)
    return float(km.median_survival_time_), float(1 - km.predict(30))


def timing_expected(c: pd.DataFrame, admin: str, cut: pd.Timestamp, draws: int = DRAWS,
                    seed: int = SEED) -> dict:
    start, end = window(admin, cut)
    prior = [a for a in ap.ADMINS if a in set(c.loc[c.request_date < start, "admin"])]
    train = c[c.admin.isin(prior)]
    coh = c[(c.request_date >= start) & (c.request_date <= end) & (c.admin == admin) & (c.entry <= 0)].copy()
    m, x = tm.fit_cox(train, "decision", ["admin", "region"])
    cols = list(m.params_.index)
    pred_admin = prior[-1]

    def design(a: str) -> np.ndarray:
        X = pd.DataFrame(0.0, index=coh.index, columns=cols)
        for t in cols:
            if t.startswith("admin_"):
                X[t] = float(t == f"admin_{a}")
            elif t.startswith("region_"):
                X[t] = (coh.region.astype(str) == t[len("region_"):]).astype(float)
            else:
                X[t] = coh[t].astype(float)
        return (X - m._norm_mean[cols]).to_numpy()

    S0 = m.baseline_survival_
    grid = S0.index.to_numpy()
    groups = coh.hazard_group.to_numpy()
    s0 = np.stack([S0[g].to_numpy() if g in S0 else np.ones(len(grid)) for g in groups])   # n × T

    rng = np.random.default_rng(seed)
    beta = rng.multivariate_normal(m.params_.to_numpy(), m.variance_matrix_.to_numpy(), size=draws)
    xa = design(pred_admin)

    def simulate(b: np.ndarray) -> tuple[float, float]:
        s = s0 ** np.exp(xa @ b)[:, None]                       # n × T survival curves
        u = rng.random(len(coh))[:, None]
        hit = s <= u
        t = np.where(hit.any(axis=1), grid[hit.argmax(axis=1)], np.inf)   # inf = not decided by 180 days
        return float(np.median(t)), float((t <= 30).mean())

    sims = np.array([simulate(b) for b in beta])
    s_hat = (s0 ** np.exp(xa @ m.params_.to_numpy())[:, None]).mean(axis=0)
    exp_median = float(grid[np.argmax(s_hat <= 0.5)]) if (s_hat <= 0.5).any() else np.inf
    exp_30 = float(1 - s_hat[grid <= 30][-1])
    by_prior = {}
    for a in prior:
        sp = (s0 ** np.exp(design(a) @ m.params_.to_numpy())[:, None]).mean(axis=0)
        by_prior[a] = float(grid[np.argmax(sp <= 0.5)])
    obs_median, obs_30 = _km(coh.stop, coh.event > 0)
    return {"admin": admin, "start": start.date(), "end": end.date(), "n": len(coh),
            "n_train": int((x.entry <= 0).sum()), "predecessor": pred_admin,
            "observed_median": obs_median, "expected_median": exp_median,
            "median_lo": float(np.quantile(sims[:, 0], 0.025)), "median_hi": float(np.quantile(sims[:, 0], 0.975)),
            "observed_30d": obs_30, "expected_30d": exp_30,
            "d30_lo": float(np.quantile(sims[:, 1], 0.025)), "d30_hi": float(np.quantile(sims[:, 1], 0.975)),
            "prior_median_min": min(by_prior.values()), "prior_median_max": max(by_prior.values())}


# ---------------------------------------------------------------- reported partisan gaps
def gov_party_rates(d: pd.DataFrame) -> pd.DataFrame:
    """Raw approval by governor party relative to the president, every administration (major disasters, states+DC,
    requests from 1980; all hazards, no damage control) and in the damage-controlled main sample."""
    b = d[(d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal & (d.request_year >= 1980)]
    w = ap.sample(d)
    rows = []
    for lab, x in (("All major-disaster requests", b), ("Main sample (1996–2026, NOAA hazards)", w)):
        g = x.dropna(subset=["gov_copartisan"]).groupby(["admin", x.gov_copartisan.astype(float)]).approved
        t = g.agg(["mean", "size"]).unstack()
        t.columns = [f"{a}_{'copartisan' if k == 1 else 'other'}" for a, k in t.columns]
        rows.append(t.reindex(tm.ADMIN_ORDER).dropna(how="all").assign(sample=lab))
    out = pd.concat(rows).rename_axis("admin").reset_index()
    out["gap_pts"] = 100 * (out.mean_copartisan - out.mean_other)
    return out


def region_split(d: pd.DataFrame, admin: str = "Trump II") -> pd.DataFrame:
    """Approval by governor party within FEMA regions for one administration (main sample, all decided requests):
    regions with requests from only one kind of governor vs regions with both."""
    w = ap.sample(d)
    x = w[(w.admin == admin)].dropna(subset=["gov_copartisan"]).copy()
    x["co"] = x.gov_copartisan.astype(bool)
    both = x.groupby("region").co.nunique() == 2
    x["regions"] = np.where(x.region.map(both), "both kinds of governor", "one kind of governor")
    t = x.groupby(["regions", "co"]).approved.agg(approved="sum", requests="size", rate="mean").reset_index()
    t["governor"] = np.where(t.co, "co-partisan", "other party")
    r129 = x[x.region.isin([1, 2, 9])]
    extra = r129.groupby("co").approved.agg(approved="sum", requests="size", rate="mean").reset_index()
    extra["regions"], extra["governor"] = "Regions 1, 2 and 9", np.where(extra.co, "co-partisan", "other party")
    return pd.concat([t, extra])[["regions", "governor", "approved", "requests", "rate"]].assign(admin=admin)


def surprising_denials(cohorts: pd.DataFrame, k: int = 8) -> pd.DataFrame:
    den = cohorts[cohorts.approved == 0].sort_values("p_expected", ascending=False)
    cols = ["admin", "state", "incident_type", "incident_name", "request_date", "decision_date", "decision_days",
            "noaa_ratio_to_threshold", "gov_copartisan", "p_expected"]
    return den.groupby("admin", sort=False).head(k)[cols]


def run(d: pd.DataFrame | None = None, draws: int = DRAWS) -> dict[str, pd.DataFrame]:
    d = pd.read_parquet(po.OUT) if d is None else d
    cut = tm.data_cut(d)
    w = ap.sample(d)
    c = tm.cox_sample(d)
    appr, timing, coh = [], [], []
    for a in COHORTS:
        r, x = approval_expected(w, a, cut, draws)
        appr.append(r)
        coh.append(x)
        timing.append(timing_expected(c, a, cut, draws))
    cohorts = pd.concat(coh)
    out = {"approval": pd.DataFrame(appr), "timing": pd.DataFrame(timing), "gov_party": gov_party_rates(d),
           "surprises": surprising_denials(cohorts), "region_split": region_split(d)}
    # sensitivity: all Trump II requests decided by the data cut (not only those made by 10 Apr 2026)
    start = inaugurations()["Trump II"]
    late = w[(w.request_date >= start) & (w.admin == "Trump II")]
    out["approval"].attrs = {"cut": cut.date(), "trump2_all_decided_n": len(late),
                             "trump2_all_decided_rate": late.approved.mean(),
                             "trump2_all_decided_by_gov": late.groupby("gov_copartisan").approved.agg(["mean", "size"])
                             .round(3).to_dict("index")}
    return out


def summarize(res: dict[str, pd.DataFrame]) -> str:
    a, t = res["approval"], res["timing"]
    L = [f"P20: each administration's first {WINDOW_DAYS} days vs a model fitted on earlier data "
         f"(data cut {a.attrs.get('cut')})", "", "== Approval (main sample, major disasters) =="]
    for r in a.itertuples():
        L.append(f"  {r.admin:<9} {r.start}–{r.end} n={r.n:>3} (train {r.n_train:>4}): observed {r.observed:.1%} vs "
                 f"expected {r.expected:.1%} [{r.lo:.1%}, {r.hi:.1%}] under {r.predecessor}; "
                 f"P(sim ≤ obs)={r.p_le_observed:.3f}; denials {r.denied} vs {r.expected_denials:.1f} expected; "
                 f"range over prior admins {r.prior_min:.1%}–{r.prior_max:.1%}; level-rate rows {r.n_level_rate}")
    L += ["", "  By governor party (relative to the president):"]
    for r in a.itertuples():
        L.append(f"  {r.admin:<9} co-partisan n={r.copartisan_n:>2}: {r.copartisan_observed:.1%} vs "
                 f"{r.copartisan_expected:.1%} [{r.copartisan_lo:.1%}, {r.copartisan_hi:.1%}] "
                 f"P={r.copartisan_p_le_observed:.3f} | other n={r.other_n:>2}: {r.other_observed:.1%} vs "
                 f"{r.other_expected:.1%} [{r.other_lo:.1%}, {r.other_hi:.1%}] P={r.other_p_le_observed:.3f}")
    L += ["", "== Time to decision (Cox, 180-day horizon) =="]
    for r in t.itertuples():
        L.append(f"  {r.admin:<9} n={r.n:>3}: median {r.observed_median:.0f} d vs expected {r.expected_median:.0f} "
                 f"[{r.median_lo:.0f}, {r.median_hi:.0f}]; decided in 30 d {r.observed_30d:.0%} vs "
                 f"{r.expected_30d:.0%} [{r.d30_lo:.0%}, {r.d30_hi:.0%}]; prior-admin medians "
                 f"{r.prior_median_min:.0f}–{r.prior_median_max:.0f}")
    L += ["", f"Trump II, all requests decided by the cut: n={a.attrs.get('trump2_all_decided_n')}, "
          f"approval {a.attrs.get('trump2_all_decided_rate', np.nan):.1%}; by governor co-partisan (1/0): "
          f"{a.attrs.get('trump2_all_decided_by_gov')}", "",
          "== Raw approval by governor party ==", res["gov_party"].round(3).to_string(), "",
          "== Denials the model expected to be approved (top by predicted probability) ==",
          res["surprises"].round(3).to_string()]
    return "\n".join(L)


def main() -> None:
    warnings.filterwarnings("ignore")
    t0 = time.time()
    res = run()
    for k, v in res.items():
        v.to_csv(TABLES / f"p20_{k}.csv", index=False)
    txt = summarize(res)
    (ROOT / "reports" / "models" / "p20_expected_output.txt").write_text(txt + "\n")
    print(txt)
    print(f"\n[{time.time() - t0:.0f}s]")


if __name__ == "__main__":
    main()
