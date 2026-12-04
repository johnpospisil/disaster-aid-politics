"""Checks on the request panel (skipped until the OpenFEMA data has been downloaded)."""

import pandas as pd
import pytest

from dap.build import requests as rq
from dap.ingest import openfema as of

pytestmark = pytest.mark.skipif(not of.MANIFEST.exists(), reason="run make ingest-fema first")


@pytest.fixture(scope="module")
def p():
    return rq.build(freeze=pd.Timestamp.max)      # everything downloaded, to compare with the sources


def test_default_build_is_frozen_at_the_release_cut(monkeypatch):
    monkeypatch.delenv("DAP_FREEZE", raising=False)
    f = rq.build()
    assert f.decision_date.max() <= pd.Timestamp(rq.RELEASE_FREEZE)
    monkeypatch.setenv("DAP_FREEZE", "latest")
    assert rq.freeze_date() is None


def test_one_row_per_request(p):
    assert p.request_number.is_unique


def test_counts_match_sources(p):
    dds = of.load("DisasterDeclarationsSummaries").drop_duplicates("disasterNumber")
    den = of.load("DeclarationDenials")
    for code, label in rq.TYPE_FROM_CODE.items():
        assert ((p.outcome == "approved") & (p.request_type == label)).sum() == (dds.declarationType == code).sum()
    assert (p.outcome == "denied").sum() == len(den)
    assert p.disaster_number.dropna().is_unique


def test_no_fire_management(p):
    assert set(p.request_type) == {"major_disaster", "emergency"}


def test_outcome_columns_consistent(p):
    assert ((p.outcome == "approved") == (p.approved == 1)).all()
    assert p.loc[p.outcome == "approved", "disaster_number"].notna().all()
    assert p.loc[p.outcome == "denied", "disaster_number"].isna().all()


def test_timing_valid_rules(p):
    v = p[p.timing_valid]
    assert (v.decision_days >= 0).all() and (v.request_year >= rq.TIMING_START_YEAR).all()
    assert not (p.flag_negative_lag & p.timing_valid).any()


def test_dates_parse(p):
    assert p.decision_date.notna().all()
    assert p.request_date.isna().sum() == p.flag_bad_request_date.sum() <= 5
    assert p.decision_date.min() >= pd.Timestamp("1953-01-01")


def test_approval_rate_plausible(p):
    a = p[(p.request_year >= 1980) & (p.request_type == "major_disaster") & p.state_or_dc & ~p.tribal]
    assert 0.70 < a.approved.mean() < 0.90


def test_hazard_groups_cover_common_types(p):
    assert (p.hazard_group == "other").mean() < 0.05


def test_appeal_links_point_to_later_approvals(p):
    d = p[p.later_approved_request.notna()]
    a = p.set_index("request_number")
    tgt = a.loc[d.later_approved_request.astype(int)]
    assert (tgt.outcome == "approved").all()
    assert (tgt.state.values == d.state.values).all()
    assert (tgt.decision_date.values >= d.decision_date.values).all()
    gap = (pd.Series(tgt.incident_begin.values) - pd.Series(d.incident_begin.values)).dt.days.abs()
    assert gap.max() <= rq.APPEAL_WINDOW_DAYS


def test_manmade_fires_are_not_natural_hazards():
    if not rq.OUT.exists():
        pytest.skip("run make build first")
    d = pd.read_parquet(rq.OUT)
    sept11 = d[d.incident_name.str.contains("FIRES AND EXPLOSIONS", case=False, na=False)]
    assert len(sept11) >= 3 and (sept11.hazard_group == "other").all()
