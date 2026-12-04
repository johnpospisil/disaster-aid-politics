import json

import pandas as pd
import pytest

from dap.build import politics as po
from dap.viz import explorer as ex

pytestmark = pytest.mark.skipif(not po.OUT.exists(), reason="run make build first")


@pytest.fixture(scope="module")
def data():
    return ex.build()


@pytest.fixture(scope="module")
def df(data):
    return pd.DataFrame(data["rows"], columns=data["fields"])


def test_sample_excludes_tribal_and_pre_1980(df):
    a = pd.read_parquet(po.OUT)
    year = a.request_date.dt.year.fillna(a.decision_date.dt.year)
    assert len(df) == ((~a.tribal) & (year >= 1980)).sum()
    assert df.req.dropna().min() >= "1980-01-01"


def test_counts_match_analysis_table(df):
    a = ex.sample()
    assert df.ok.sum() == a.approved.sum()
    assert (df.type == "DR").sum() == (a.request_type == "major_disaster").sum()
    assert df.pa.sum() == pytest.approx(a.pa_fed_2025.sum(), rel=1e-6)
    assert df.groupby("state").size().to_dict() == a.groupby("state").size().to_dict()


def test_damage_ratio_only_where_noaa_covers_the_hazard(df):
    a = ex.sample()
    covered = a.noaa_full_coverage.fillna(False).astype(bool)
    assert df.ratio.notna().sum() == (covered & a.noaa_ratio_to_threshold.notna()).sum()
    assert df.days.notna().sum() == a.timing_valid.sum()


def test_json_is_strict_and_admins_ordered(data):
    json.dumps(data, allow_nan=False)
    names = [a["name"] for a in data["meta"]["admins"]]
    starts = [a["start"] for a in data["meta"]["admins"]]
    assert names == ex.ADMINS and starts == sorted(starts)
    assert set(pd.DataFrame(data["rows"], columns=data["fields"]).admin) <= set(names)


def test_title_case_keeps_joining_words_lower():
    assert ex._title("SEVERE STORMS AND FLOODING") == "Severe Storms and Flooding"
    assert ex._title("HURRICANE IKE") == "Hurricane Ike"
