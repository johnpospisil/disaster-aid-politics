import pandas as pd
import pytest

from dap import eda
from dap.build import politics as po


def test_wilson_interval():
    lo, hi = eda.wilson(pd.Series([8]), pd.Series([10]))
    assert lo[0] == pytest.approx(0.490, abs=0.002) and hi[0] == pytest.approx(0.943, abs=0.002)


needs = pytest.mark.skipif(not po.OUT.exists(), reason="run make build first")


@needs
def test_per_year_matches_panel():
    d = eda.load()
    t = eda.per_year(d)
    assert t.loc[2011, "declarations"] == 96 and t.loc[2020, "covid"] > 50
    assert (t.non_covid >= 0).all()


@needs
def test_by_admin_covers_all_and_rates_valid():
    a = eda.by_admin(eda.load())
    assert list(a.index) == eda.ADMIN_ORDER
    assert ((a.ci_lo <= a.approval_rate) & (a.approval_rate <= a.ci_hi)).all()
    assert a.requests.sum() == len(eda.dr_states(eda.load()))
