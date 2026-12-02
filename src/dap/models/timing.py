"""Decision timing (P17): days from a state's request to FEMA's decision, with approval and denial as
competing outcomes.

Sample: major-disaster requests, 50 states + DC, non-tribal, valid request dates (1980+).

Two data limits shape the design.
1. Pending requests are not in OpenFEMA. Requests enter the data only once decided, so for recent requests
   only the quick decisions are visible. Every analysis therefore uses a common data cut (CUT: the earlier of
   the last decision date in the declarations and the denials files, because denials are published with a lag)
   and a fixed follow-up horizon (HORIZON days). Only requests made at least HORIZON days before the cut are
   kept, and decisions after HORIZON days (or after the cut) count as "not yet decided" (censored). A request
   made before cut − HORIZON that is still pending at the cut is missing altogether; historically few requests
   wait that long (reported in `pending_risk`), but recent waits may still be understated.
2. Requests can straddle an inauguration. Timing is attributed to the president in office while the request
   waits: each request's clock is split at inauguration day into an episode under the outgoing administration
   (censored at the handover) and one under the incoming administration (left-truncated entry). Political
   alignment variables are recomputed for each episode.

Political variables are measured at the request (not the decision, which would condition on the outcome):
election year = the request's calendar year; co-partisan governor and state-voted-for-president's-party use
the president of each episode.

Methods
- Kaplan-Meier time to any decision and Aalen-Johansen cumulative incidence of approval and of denial
  (competing outcomes), by administration (1980–2026, descriptive, no damage control) and by alignment.
- Cause-specific Cox models (1996–2026 main sample, with the P13 damage controls): hazard of any decision,
  of approval and of denial. Covariates: political variables, damage, administration and FEMA-region
  indicators; baseline hazard stratified by hazard type; SEs clustered by state. Hazard ratio > 1 = sooner.
  Also fitted separately for each administration (region indicators, hazard strata) for any decision and
  approval; denials are too few per administration (20–81 events for ~20 parameters) to fit reliably.
  Sensitivity: the pooled any-decision model without requests made in 2020 (COVID-era slowdowns).

Associations only, never intent. Run with `python -m dap.models.timing`.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from lifelines import CoxPHFitter, KaplanMeierFitter
from lifelines.statistics import proportional_hazard_test
from statsmodels.stats.multitest import multipletests

from dap.build import politics as po
from dap.ingest import elections as el
from dap.models import approval as ap

TABLES = ap.TABLES
HORIZON = 180
SENS_HORIZON = 365
CHECK_DAYS = (30, 60, 90, 180)
ADMIN_ORDER = ["Carter", "Reagan", "Bush 41", *ap.ADMINS]
POLITICAL = ap.POLITICAL
DAMAGE = ap.DAMAGE
LABELS = {**ap.LABELS, "pres_election_year": "Requested in a presidential election year"}
MIN_GROUP = 10
ENTRY0 = -1e-6   # the clock starts just before day 0 so that same-day decisions are events (lifelines needs entry < stop)
OUTCOMES = {"decision": "Any decision", "approval": "Approval", "denial": "Denial"}
ADMIN_OUTCOMES = ["decision", "approval"]   # 20–81 denials per administration: too few events for ~20 parameters


def data_cut(d: pd.DataFrame) -> pd.Timestamp:
    """Earliest of the per-source last decision dates: after it, at least one source may be incomplete."""
    return pd.Timestamp(d.groupby("source").decision_date.max().min())


def base(d: pd.DataFrame) -> pd.DataFrame:
    return d[(d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal & d.timing_valid].copy()


def episodes(d: pd.DataFrame | None = None, horizon: int = HORIZON, cut: pd.Timestamp | None = None) -> pd.DataFrame:
    """One row per request and administration it waited under: entry, stop (days), event (0/1/2)."""
    d = pd.read_parquet(po.OUT) if d is None else d
    cut = cut or data_cut(d)
    w = base(d)
    w = w[w.request_date <= cut - pd.Timedelta(days=horizon)].copy()
    decided = (w.decision_date <= cut) & (w.decision_days <= horizon)
    w["stop"] = np.where(decided, w.decision_days, horizon).astype(float)
    w["event"] = np.where(decided, np.where(w.approved == 1, 1, 2), 0)
    w["entry"] = ENTRY0

    pres = el.presidents()
    starts = pres.start.to_numpy()
    i = np.searchsorted(starts, w.request_date.to_numpy(), side="right") - 1
    w["admin"] = pres.president.iloc[i].map(po.ADMIN_SHORT).to_numpy()
    w["pres_party"] = pres.party.iloc[i].to_numpy()
    nxt = pd.Series(pres.start.reindex(i + 1).to_numpy(), index=w.index)
    handover = (nxt - w.request_date).dt.days        # day of the next inauguration (incoming president's)
    cross = handover.notna() & (handover <= w.stop) & (handover < horizon)

    first = w.copy()
    first.loc[cross, "stop"] = handover[cross] - 0.5
    first.loc[cross, "event"] = 0
    second = w[cross].copy()
    j = i[cross.to_numpy()] + 1
    second["entry"] = handover[cross] - 0.5
    second["admin"] = pres.president.iloc[j].map(po.ADMIN_SHORT).to_numpy()
    second["pres_party"] = pres.party.iloc[j].to_numpy()
    e = pd.concat([first, second]).sort_index(kind="stable")
    e["episode"] = e.groupby("request_number").cumcount() + 1
    e["crossed"] = e.request_number.isin(w.request_number[cross])
    e["gov_copartisan"] = (e.gov_party == e.pres_party).astype(float)
    e["state_won_by_pres_party"] = (e.prev_winner == e.pres_party).astype(float)
    e["pres_election_year"] = (e.request_date.dt.year % 4 == 0).astype(float)
    e.attrs = {"cut": cut, "horizon": horizon}
    return e


def pending_risk(d: pd.DataFrame | None = None, horizon: int = HORIZON) -> pd.DataFrame:
    """Share of each administration's (decided) requests that waited longer than the horizon, by request-date
    administration. A guide to how many requests could be pending yet unseen at the data cut."""
    d = pd.read_parquet(po.OUT) if d is None else d
    e = episodes(d, horizon=horizon)
    first = e[e.episode == 1]
    return first.groupby("admin").agg(requests=("event", "size"),
                                      over_horizon=("decision_days", lambda x: (x > horizon).mean())
                                      ).reindex([a for a in ADMIN_ORDER if a in set(first.admin)])


def aalen_johansen(stop: pd.Series, event: pd.Series, entry: pd.Series) -> pd.DataFrame:
    """Cumulative incidence of approval (event 1) and denial (event 2) with left truncation, computed directly
    (lifelines' fitter jitters tied times, which breaks entry < stop). At each event time t:
    CIF_k(t) = sum_{s<=t} S(s-) * d_k(s) / n(s), with n(s) = #(entry < s <= stop) and S the all-cause KM."""
    stop, event, entry = (np.asarray(v, dtype=float) for v in (stop, event, entry))
    times = np.unique(stop[event > 0])
    s_prev, c1, c2, rows = 1.0, 0.0, 0.0, []
    for t in times:
        n = ((entry < t) & (stop >= t)).sum()
        d1 = ((stop == t) & (event == 1)).sum()
        d2 = ((stop == t) & (event == 2)).sum()
        c1 += s_prev * d1 / n
        c2 += s_prev * d2 / n
        s_prev *= 1 - (d1 + d2) / n
        rows.append((t, c1, c2, s_prev))
    return pd.DataFrame(rows, columns=["day", "approved", "denied", "pending"]).set_index("day")


def _at(cif: pd.DataFrame, col: str, k: float) -> float:
    x = cif.loc[cif.index <= k, col]
    return float(x.iloc[-1]) if len(x) else 0.0


def km_table(e: pd.DataFrame, by: str, order: list | None = None) -> pd.DataFrame:
    """Median days to decision (KM, with 95% CI) and cumulative incidence of approval and denial."""
    rows = []
    for g, x in e.groupby(by):
        km = KaplanMeierFitter().fit(x.stop, x.event > 0, entry=x.entry)
        ci = km.confidence_interval_
        lo = ci.index[ci.iloc[:, 0] <= 0.5].min()
        hi = ci.index[ci.iloc[:, 1] <= 0.5].min()
        r = {by: g, "requests": int((x.entry <= 0).sum()), "episodes": len(x),
             "decisions": int((x.event > 0).sum()), "median_days": km.median_survival_time_,
             "median_lo": lo, "median_hi": hi if pd.notna(hi) else np.inf,
             "p75_days": km.percentile(0.25)}
        for k in CHECK_DAYS:
            r[f"decided_{k}d"] = 1 - km.predict(k)
        cif = aalen_johansen(x.stop, x.event, x.entry)
        for name in ("approved", "denied"):
            for k in (30, 90, HORIZON):
                r[f"{name}_{k}d"] = _at(cif, name, k)
        rows.append(r)
    t = pd.DataFrame(rows).set_index(by)
    return t.reindex([o for o in order if o in t.index]) if order else t


def cif_curves(e: pd.DataFrame, by: str = "admin", grid: np.ndarray | None = None) -> pd.DataFrame:
    """Cumulative incidence of approval and denial on a day grid, for plotting."""
    grid = np.arange(0, e.attrs.get("horizon", HORIZON) + 1) if grid is None else grid
    rows = []
    for g, x in e.groupby(by):
        cif = aalen_johansen(x.stop, x.event, x.entry)
        rows.append(pd.DataFrame({"group": g, "day": grid,
                                  **{c: [_at(cif, c, k) for k in grid] for c in ("approved", "denied")}}))
    return pd.concat(rows, ignore_index=True)


def cox_sample(d: pd.DataFrame | None = None, horizon: int = HORIZON) -> pd.DataFrame:
    """Episodes for the 1996–2026 main sample, with the P13 damage controls."""
    d = pd.read_parquet(po.OUT) if d is None else d
    e = episodes(d, horizon=horizon)
    s = ap.sample(d)[["request_number", "region", *DAMAGE]]
    e = e.drop(columns=[c for c in ("region", *DAMAGE) if c in e]).merge(s, on="request_number")
    e["sen_on_fema_committee"] = e.sen_on_fema_committee.fillna(False).astype(float)
    e["swing"] = e.swing.astype(float)
    e.attrs = {"cut": data_cut(d), "horizon": horizon}
    return e.dropna(subset=POLITICAL + DAMAGE + ["state", "hazard_group", "admin"])


def fit_cox(e: pd.DataFrame, outcome: str, fes: list[str], terms: list[str] | None = None):
    """Cause-specific Cox model. outcome: 'decision' (any), 'approval' or 'denial'."""
    terms = [t for t in (terms or POLITICAL + DAMAGE) if e[t].nunique() > 1]
    # binary terms need both values on at least MIN_GROUP requests (e.g. Trump II's only election-year rows are
    # a few 2024 requests carried over the inauguration)
    terms = [t for t in terms if e[t].nunique() > 2 or e[t].value_counts().min() >= MIN_GROUP]
    ev = {"decision": e.event > 0, "approval": e.event == 1, "denial": e.event == 2}[outcome]
    x = e[terms + ["entry", "stop", "state", "hazard_group"]].assign(ev=ev.astype(int))
    for f in fes:
        dm = pd.get_dummies(e[f].astype(str), prefix=f, drop_first=True, dtype=float)
        x = pd.concat([x, dm], axis=1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = CoxPHFitter(penalizer=1e-4).fit(x, duration_col="stop", event_col="ev", entry_col="entry",
                                            strata=["hazard_group"], cluster_col="state")
    return m, x


def hr_table(m, terms: list[str]) -> pd.DataFrame:
    s = m.summary
    t = [x for x in terms if x in s.index]
    out = pd.DataFrame({"coef": s.loc[t, "coef"], "se": s.loc[t, "se(coef)"], "p": s.loc[t, "p"],
                        "hr": s.loc[t, "exp(coef)"], "hr_lo": s.loc[t, "exp(coef) lower 95%"],
                        "hr_hi": s.loc[t, "exp(coef) upper 95%"]}).rename_axis(None)
    out["label"] = out.index.map(LABELS)
    return out


def ph_check(x: pd.DataFrame, terms: list[str]) -> pd.DataFrame:
    """Schoenfeld-residual test of proportional hazards (rank transform) for the listed terms. lifelines has no
    residuals under left truncation, so this refits on first episodes only (all but a handful of requests)."""
    y = x[x.entry <= 0].drop(columns=["entry", "state"])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = CoxPHFitter(penalizer=1e-4).fit(y, duration_col="stop", event_col="ev", strata=["hazard_group"])
        r = proportional_hazard_test(m, y, time_transform="rank").summary
    return r.loc[[t for t in terms if t in r.index], ["test_statistic", "p"]]


def run(d: pd.DataFrame | None = None) -> dict[str, pd.DataFrame]:
    d = pd.read_parquet(po.OUT) if d is None else d
    out = {}
    e = episodes(d)
    out["km_admin"] = km_table(e, "admin", ADMIN_ORDER)
    out["km_admin"].attrs = dict(e.attrs)
    out["cif_admin"] = cif_curves(e)
    e365 = episodes(d, horizon=SENS_HORIZON)
    out["km_admin_365"] = km_table(e365, "admin", ADMIN_ORDER)
    out["pending_risk"] = pending_risk(d)

    c = cox_sample(d)
    rows = []
    for v in ("gov_copartisan", "swing"):
        t = km_table(c, v).reset_index().rename(columns={v: "group"}).assign(var=v)
        rows.append(t)
    out["km_alignment"] = pd.concat(rows, ignore_index=True)

    pooled, ph = [], []
    for o in OUTCOMES:
        m, x = fit_cox(c, o, ["admin", "region"])
        pooled.append(hr_table(m, POLITICAL + DAMAGE).assign(outcome=o, n=int((x.entry <= 0).sum()),
                                                            events=int(x.ev.sum())))
        if o == "decision":
            ph.append(ph_check(x, POLITICAL + DAMAGE).assign(outcome=o))
    out["cox_pooled"] = pd.concat(pooled)
    out["cox_pooled"].attrs = {"n_requests": int(c.request_number.nunique()), "n_episodes": len(c),
                               "years": (int(c.request_year.min()), int(c.request_year.max()))}
    out["ph_check"] = pd.concat(ph)
    m, x = fit_cox(c[c.request_date.dt.year != 2020], "decision", ["admin", "region"])
    out["cox_no2020"] = hr_table(m, POLITICAL + DAMAGE).assign(outcome="decision", n=int((x.entry <= 0).sum()),
                                                              events=int(x.ev.sum()))

    rows = []
    for a in ap.ADMINS:
        ca = c[c.admin == a]
        for o in ADMIN_OUTCOMES:
            m, x = fit_cox(ca, o, ["region"])
            rows.append(hr_table(m, POLITICAL + DAMAGE).assign(admin=a, outcome=o, n=len(x), events=int(x.ev.sum())))
    b = pd.concat(rows)
    pol = b.index.isin(POLITICAL)
    for o in ADMIN_OUTCOMES:
        k = pol & (b.outcome == o)
        b.loc[k, "p_holm"] = multipletests(b.loc[k, "p"], method="holm")[1]
        b.loc[k, "q_bh"] = multipletests(b.loc[k, "p"], method="fdr_bh")[1]
    out["cox_by_admin"] = b
    return out


def summarize(res: dict[str, pd.DataFrame]) -> str:
    k = res["km_admin"]
    a = k.attrs
    lines = [f"DATA CUT {a['cut']:%Y-%m-%d}; horizon {a['horizon']} days; requests made by "
             f"{a['cut'] - pd.Timedelta(days=a['horizon']):%Y-%m-%d}",
             "\nTIME TO DECISION BY ADMINISTRATION (KM; attributed to the president while the request waits):",
             k[["requests", "episodes", "decisions", "median_days", "median_lo", "median_hi", "p75_days",
                "decided_30d", "decided_90d", "decided_180d", "approved_90d", "denied_90d", "approved_180d",
                "denied_180d"]].round(3).to_string(),
             f"\nSENSITIVITY: {SENS_HORIZON}-day horizon (requests made a year before the cut):",
             res["km_admin_365"][["requests", "median_days", "median_lo", "median_hi", "decided_90d",
                                  "decided_180d"]].round(3).to_string(),
             f"\nSHARE OF DECIDED REQUESTS THAT WAITED > {HORIZON} DAYS (request-date administration):",
             res["pending_risk"].round(3).to_string(),
             "\nBY ALIGNMENT (1996–2026 main sample, no controls):",
             res["km_alignment"][["var", "group", "requests", "median_days", "median_lo", "median_hi",
                                  "decided_30d", "decided_90d", "approved_180d", "denied_180d"]].round(3).to_string()]
    p = res["cox_pooled"]
    pa = p.attrs
    lines.append(f"\nCOX, POOLED (admin + region indicators, hazard strata, state clusters), "
                 f"{pa['n_requests']} requests / {pa['n_episodes']} episodes, requested {pa['years']}; HR > 1 = sooner:")
    for o, name in OUTCOMES.items():
        t = p[p.outcome == o]
        lines.append(f"  {name} (events={t.events.iloc[0]}):")
        lines.append(t[["label", "hr", "hr_lo", "hr_hi", "p"]].round(3).to_string())
    lines.append("\nSENSITIVITY: any decision, without requests made in 2020:")
    lines.append(res["cox_no2020"][["label", "hr", "hr_lo", "hr_hi", "p"]].round(3).to_string())
    lines.append("\nPROPORTIONAL-HAZARDS CHECK (any decision, Schoenfeld rank test):")
    lines.append(res["ph_check"].round(3).to_string())
    b = res["cox_by_admin"]
    for o in ADMIN_OUTCOMES:
        name = OUTCOMES[o]
        x = b[b.index.isin(POLITICAL) & (b.outcome == o)]
        piv = x.reset_index().pivot(index="index", columns="admin", values="hr")
        lines.append(f"\nBY ADMINISTRATION — {name} hazard ratios (region indicators, hazard strata):")
        lines.append(piv[[a for a in ap.ADMINS if a in piv]].round(2).to_string())
        lines.append("events: " + str(b[b.outcome == o].groupby("admin").events.first()[ap.ADMINS].to_dict()))
        sig = x[x.p < 0.05]
        lines.append(f"tests: {len(x)}; p<0.05: {len(sig)} (~{0.05 * len(x):.1f} by chance)")
        if len(sig):
            lines.append(sig[["admin", "label", "hr", "p", "p_holm", "q_bh"]].round(3).to_string())
    return "\n".join(lines)


def main() -> None:
    res = run()
    TABLES.mkdir(parents=True, exist_ok=True)
    for k in ("km_admin", "km_admin_365", "pending_risk", "km_alignment", "cox_pooled", "cox_no2020", "ph_check",
              "cox_by_admin"):
        res[k].to_csv(TABLES / f"p17_{k}.csv")
    print(summarize(res))


if __name__ == "__main__":
    main()
