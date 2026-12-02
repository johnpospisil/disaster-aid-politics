import numpy as np
import pandas as pd
import pytest

from dap.ingest import noaa_storms as ns
from dap.ingest.thresholds import load_cpi


@pytest.mark.parametrize("raw,expected", [
    ("1.5M", 1.5e6), ("1.50K", 1500.0), ("10.00K", 10_000.0), ("2.10B", 2.1e9),
    ("0", 0.0), ("0.00K", 0.0), ("K", 0.0), ("5k", 5000.0), (".5M", 5e5), ("250", 250.0),
    ("3H", 300.0), (" 1.2M ", 1.2e6),
])
def test_parse_damage_values(raw, expected):
    assert ns.parse_damage([raw])[0] == pytest.approx(expected)


@pytest.mark.parametrize("raw", ["", None, np.nan, "abc", "1.5X", "M1"])
def test_parse_damage_missing_or_bad_is_nan(raw):
    assert np.isnan(ns.parse_damage([raw])[0])


def test_blank_is_not_zero():
    out = ns.parse_damage(["", "0K"])
    assert np.isnan(out[0]) and out[1] == 0.0


def test_tidy_dates_and_inflation():
    raw = pd.DataFrame({
        "EVENT_ID": [1, 2], "EPISODE_ID": [10, 20], "STATE": ["texas ", "OHIO"], "STATE_FIPS": [48, 39],
        "YEAR": [2000, 2025], "BEGIN_YEARMONTH": [200001, 202512], "BEGIN_DAY": [15, 31],
        "END_YEARMONTH": [200001, 202601], "END_DAY": [16, 1], "EVENT_TYPE": ["Flood", "Hail"],
        "CZ_TYPE": ["C", "Z"], "CZ_FIPS": [201, 5], "CZ_NAME": ["HARRIS", "X"],
        "DEATHS_DIRECT": [1, 0], "DEATHS_INDIRECT": [np.nan, 2], "INJURIES_DIRECT": [0, 0],
        "INJURIES_INDIRECT": [0, 0], "DAMAGE_PROPERTY": ["1.00M", ""], "DAMAGE_CROPS": ["0K", "5K"],
    })
    d = ns.tidy(raw)
    assert d.begin_date.tolist() == [pd.Timestamp("2000-01-15"), pd.Timestamp("2025-12-31")]
    assert d.end_date[1] == pd.Timestamp("2026-01-01")
    assert d.state.tolist() == ["TEXAS", "OHIO"]
    cpi = load_cpi()
    assert d.dmg_property_2025[0] == pytest.approx(1e6 * cpi[2025] / cpi[2000])
    assert np.isnan(d.dmg_property_2025[1]) and not d.dmg_property_reported[1]
    assert d.dmg_total_2025[1] == pytest.approx(5000.0)  # crops only; NaN property does not zero it out
    assert d.deaths.tolist() == [1, 2]


needs_data = pytest.mark.skipif(not ns.OUT.exists(), reason="run make ingest-noaa first")


@needs_data
def test_built_table():
    d = pd.read_parquet(ns.OUT, columns=["event_id", "begin_date", "event_type", "dmg_property",
                                         "damage_property"])
    assert d.event_id.is_unique
    assert d.begin_date.dt.year.min() == 1980
    assert d.begin_date.notna().mean() > 0.999
    # every non-blank damage string parsed
    bad = d.damage_property.notna() & d.dmg_property.isna()
    assert bad.sum() == 0, d.loc[bad, "damage_property"].value_counts().head()
    # NOAA logs only hail / thunderstorm wind / tornado before 1996
    early = set(d.loc[d.begin_date.dt.year < 1996, "event_type"].unique())
    assert early <= {"Hail", "Thunderstorm Wind", "Tornado"}
    assert d.loc[d.begin_date.dt.year >= 1996, "event_type"].nunique() > 40
