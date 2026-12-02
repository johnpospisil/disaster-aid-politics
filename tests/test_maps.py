import numpy as np
import pytest

from dap.build import politics as po
from dap.viz import maps as mp

pytestmark = pytest.mark.skipif(not po.OUT.exists(), reason="run make build first")


@pytest.fixture(scope="module")
def t():
    return mp.state_table()


def test_state_table_covers_states_and_sums(t):
    from dap.models import aid_ppml as pp
    w = pp.sample()
    assert len(t) == 51 and t.declarations.sum() == len(w)
    assert t.pa_2025.sum() == pytest.approx(w.pa_fed_2025.sum())
    assert t.attrs["national"] == pytest.approx(w.pa_fed_2025.sum() / w.noaa_dmg_2025.sum())


def test_ratio_is_pa_per_capita_over_damage_per_capita(t):
    assert np.allclose(t.pa_per_dollar, t.pa_per_resident / t.noaa_per_resident)
    assert t.cls.notna().all()
    assert t.pa_per_dollar.idxmax() == "NY"      # Sandy: NOAA recorded a fraction of the damage


def test_bins_cover_range(t):
    assert t.pa_per_dollar.min() >= mp.BINS[0] and len(mp.RAMP) == len(mp.BIN_LABELS) == len(mp.BINS) - 1
