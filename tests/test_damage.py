import numpy as np
import pandas as pd
import pytest

from dap.build import damage as dm


def test_window_defaults_buffer_and_cap():
    begin = pd.Series(pd.to_datetime(["2020-01-10", "2020-01-10", "2020-01-10", "2020-01-10"]))
    end = pd.Series(pd.to_datetime(["2020-01-12", None, "2020-06-30", "2020-01-01"]))
    lo, hi, capped = dm.incident_window(begin, end)
    b = pd.to_timedelta(unit='D', arg=dm.BUFFER_DAYS)
    assert (lo == begin - b).all()
    assert hi[0] == pd.Timestamp("2020-01-12") + b
    assert hi[1] == begin[1] + pd.to_timedelta(unit='D', arg=dm.DEFAULT_LEN_DAYS) + b   # missing end
    assert hi[2] == begin[2] + pd.to_timedelta(unit='D', arg=dm.MAX_WINDOW_DAYS) + b and capped[2]  # long incident capped
    assert hi[3] == begin[3] + b                                             # end before begin -> begin
    assert list(capped) == [False, False, True, False]


def _noaa(rows):
    n = pd.DataFrame(rows, columns=["st", "begin_date", "event_type", "dmg", "deaths"])
    n["begin_date"] = pd.to_datetime(n.begin_date)
    n = n.assign(dmg_total_2025=n.dmg, dmg_property_2025=n.dmg, dmg_property=n.dmg, injuries=0.0,
                 cz_type="C", area=["C1-" + str(i) for i in range(len(n))])
    return n.sort_values(["st", "begin_date"]).reset_index(drop=True)


def _req(**kw):
    base = {"request_number": 1, "state": "TX", "hazard_group": "flood", "incident_type": "Flood",
            "incident_begin": pd.Timestamp("2020-05-10"), "incident_end": pd.Timestamp("2020-05-12")}
    return pd.DataFrame([{**base, **kw}])


def test_match_filters_state_dates_and_types():
    n = _noaa([
        ("TX", "2020-05-11", "Flash Flood", 100.0, 1),   # in
        ("TX", "2020-05-08", "Flood", 50.0, 0),          # in (buffer)
        ("TX", "2020-05-11", "Drought", 999.0, 0),       # wrong type
        ("TX", "2020-06-30", "Flood", 999.0, 0),         # outside window
        ("OK", "2020-05-11", "Flood", 999.0, 0),         # other state
    ])
    m = dm.match_noaa(_req(), n).iloc[0]
    assert m.noaa_events == 2 and m.noaa_dmg_2025 == 150.0 and m.noaa_deaths == 1


def test_match_no_events_is_zero_uncovered_is_nan():
    n = _noaa([("TX", "2019-01-01", "Flood", 5.0, 0)])
    m = dm.match_noaa(_req(), n).iloc[0]
    assert m.noaa_events == 0 and m.noaa_dmg_2025 == 0.0
    q = dm.match_noaa(_req(hazard_group="biological", incident_type="Biological"), n).iloc[0]
    assert not q.noaa_hazard_covered and np.isnan(q.get("noaa_dmg_2025", np.nan))
    e = dm.match_noaa(_req(hazard_group="geologic", incident_type="Earthquake"), n).iloc[0]
    assert not e.noaa_hazard_covered


def test_events_with_blank_damage_count_as_zero():
    n = _noaa([("TX", "2020-05-11", "Flood", np.nan, 0)])
    m = dm.match_noaa(_req(), n).iloc[0]
    assert m.noaa_events == 1 and m.noaa_dmg_2025 == 0.0


def test_every_hazard_group_mapped():
    from dap.build.requests import HAZARD_GROUP
    assert set(HAZARD_GROUP.values()) - {"biological"} <= set(dm.NOAA_TYPES)


needs = pytest.mark.skipif(not dm.OUT.exists(), reason="run python -m dap.build.damage first")


@needs
def test_built_table():
    d = pd.read_parquet(dm.OUT)
    assert d.request_number.is_unique and len(d) == 4914
    w = d[(d.request_year >= 1996) & (d.request_type == "major_disaster") & d.state_or_dc & ~d.tribal
          & d.noaa_hazard_covered]
    assert w.state_pop.notna().all() and w.pc_threshold_2025.notna().all()
    # damage separates outcomes
    med = w.groupby("approved").noaa_ratio_to_threshold.median()
    assert med[1] > 2 * med[0]
    # known cases
    k = d.set_index("disaster_number")
    assert k.loc[1603, "noaa_dmg_2025"] > 50e9          # Katrina, Louisiana
    assert k.loc[4856, "flag_noaa_below_pa"]             # Jan 2025 LA wildfires: NOAA ~ $0
    assert k.loc[4085, "flag_noaa_below_pa"]             # Sandy, New York
    assert (d.pa_fed_2025.dropna() >= 0).all()
    assert d.loc[d.approved == 0, "pa_fed_2025"].isna().all()
