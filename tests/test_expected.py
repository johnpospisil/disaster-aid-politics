"""P20: each administration's opening window vs a model fitted on earlier data."""

import pandas as pd
import pytest

from dap.build import politics as po
from dap.models import expected as ex

pytestmark = pytest.mark.skipif(not po.OUT.exists(), reason="analysis table not built")


@pytest.fixture(scope="module")
def res():
    return ex.run(draws=1000)


def test_windows_are_equal_length():
    cut = pd.Timestamp("2026-10-07")
    s, e = ex.window("Trump II", cut)
    assert (s, e) == (pd.Timestamp("2025-01-20"), pd.Timestamp("2026-04-10"))
    s, e = ex.window("Obama", cut)
    assert (e - s).days == ex.WINDOW_DAYS


def test_training_data_precede_each_window(res):
    a = res["approval"].set_index("admin")
    assert a.n_train.is_monotonic_increasing
    assert a.loc["Trump II", "predecessor"] == "Biden" and a.loc["Bush 43", "predecessor"] == "Clinton"


def test_pinned_comparison(res):
    a = res["approval"].set_index("admin")
    t2 = a.loc["Trump II"]
    assert t2.n == 70 and t2.observed == pytest.approx(0.686, abs=0.001)
    assert t2.expected == pytest.approx(0.871, abs=0.01)
    assert t2.observed < t2.lo                                      # below its 95% prediction interval
    assert t2.other_observed == pytest.approx(0.515, abs=0.001) and t2.other_p_le_observed < 0.005
    assert t2.copartisan_lo <= t2.copartisan_observed <= t2.copartisan_hi
    assert a.loc["Obama", "observed"] > a.loc["Obama", "hi"]         # deviations in both directions exist
    t = res["timing"].set_index("admin")
    assert t.loc["Trump II", "observed_median"] == 49
    assert t.loc["Trump II", "observed_30d"] < t.loc["Trump II", "d30_lo"]


def test_gov_party_rates(res):
    g = res["gov_party"]
    g = g[g["sample"].str.startswith("All")].set_index("admin")
    assert g.loc["Trump II", "gap_pts"] == pytest.approx(29.1, abs=0.1)
    assert g.drop(index="Trump II").gap_pts.abs().max() < 11
