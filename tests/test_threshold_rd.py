"""P18 threshold RD: estimator recovers a known jump, and pinned estimates."""

import numpy as np
import pandas as pd
import pytest

from dap.build import politics as po
from dap.models import threshold_rd as rdm

needs = pytest.mark.skipif(not po.OUT.exists(), reason="analysis table not built")


def test_rd_recovers_synthetic_jump():
    rng = np.random.default_rng(18)
    n = 20000
    r = rng.uniform(-3, 3, n)
    p = 0.6 + 0.03 * r + 0.15 * (r >= 0)
    w = pd.DataFrame({"r": r, "approved": (rng.random(n) < p).astype(float), "cl": rng.integers(0, 50, n)})
    est = rdm.rd(w)
    assert est["ci_lo"] < 0.15 < est["ci_hi"]
    assert est["coef"] == pytest.approx(0.15, abs=0.08)
    w0 = w.assign(approved=(rng.random(n) < 0.6 + 0.03 * r).astype(float))
    assert rdm.rd(w0)["p"] > 0.01


@needs
def test_pinned_rd():
    res = rdm.run()
    m = res["main"].iloc[0]
    assert res["main"].attrs["n"] == 1743
    assert m.coef == pytest.approx(0.115, abs=0.002)
    assert m.h == pytest.approx(1.925, abs=0.01)
    assert 0.05 < m.p_robust < 0.06
    assert res["density"]["p"] > 0.5
    assert (res["placebo"].p > 0.3).all()
    assert (res["sensitivity"].coef > 0).all()
    lp = res["local_lpm"]
    assert (lp[["p_below", "p_above", "p_diff"]] > 0.15).all().all()
    ba = res["by_admin"]
    assert list(ba.index) == ["Clinton", "Bush 43", "Obama", "Trump I", "Biden", "Trump II"]
    assert (ba.p_holm < 0.05).sum() == 1
