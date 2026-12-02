import pandas as pd
import pytest

from dap.build import politics as po


def s(*dates):
    return pd.Series(pd.to_datetime(list(dates)))


def test_president_on_inauguration_day():
    p = po.president_on(s("2021-01-19", "2021-01-20", "2025-03-01", "1996-06-01"))
    assert p.president.tolist() == ["Donald J. Trump (1st term)", "Joseph R. Biden",
                                    "Donald J. Trump (2nd term)", "Bill Clinton"]
    assert p.party.tolist() == ["R", "D", "R", "D"]


def test_previous_pres_election():
    y = po.previous_pres_election(s("2020-11-02", "2020-11-04", "2021-06-01", "1996-01-01", "2024-11-06"))
    assert y.tolist() == [2016, 2020, 2020, 1992, 2024]


def test_days_to_next_election():
    d = po.days_to_next_election(s("2024-11-04", "2024-11-06", "2023-11-08"))
    assert d.tolist() == [1, (pd.Timestamp("2026-11-03") - pd.Timestamp("2024-11-06")).days,
                          (pd.Timestamp("2024-11-05") - pd.Timestamp("2023-11-08")).days]


def test_congress_on():
    assert po.congress_on(s("2021-01-02", "2021-01-03", "2005-08-29", "2026-12-01")).tolist() == [116, 117, 109, 119]


needs = pytest.mark.skipif(not po.OUT.exists(), reason="run python -m dap.build.politics first")


@pytest.fixture(scope="module")
def d():
    return pd.read_parquet(po.OUT)


@needs
def test_analysis_table_shape(d):
    assert len(d) == 4914 and d.request_number.is_unique
    w = d[(d.request_year >= 1996) & (d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal]
    assert w.prev_margin_dr.notna().all() and w.gov_party.notna().all() and w.pres_party.notna().all()
    assert w.loc[w.state != "DC", "sen_copartisan"].notna().all()
    assert w.admin.notna().all()


@needs
def test_swing_definitions_nested(d):
    w = d.dropna(subset=["abs_margin"])
    assert (w.swing3 <= w.swing5).all() and (w.swing5 <= w.swing10).all()
    assert (w.swing == w.swing5).all()


@needs
@pytest.mark.parametrize("dn,admin,swing,gov_copartisan,sen_cop", [
    (1545, "Bush 43", True, True, 0),      # FL Charley 2004: FL 2000 margin -0.01; Gov. Jeb Bush (R)
    (1603, "Bush 43", False, False, 1),    # LA Katrina 2005: Gov. Blanco (D); Sen. Vitter (R)
    (4085, "Obama", False, True, 2),       # NY Sandy 2012: Gov. Cuomo (D)
    (4332, "Trump I", False, True, 2),     # TX Harvey 2017: Gov. Abbott (R)
    (4834, "Biden", True, False, 0),       # FL Milton 2024: FL 2020 margin R+3.4; Gov. DeSantis (R)
])
def test_known_requests(d, dn, admin, swing, gov_copartisan, sen_cop):
    r = d.set_index("disaster_number").loc[dn]
    assert r.admin == admin and bool(r.swing) == swing and bool(r.gov_copartisan) == gov_copartisan
    assert r.sen_copartisan == sen_cop
