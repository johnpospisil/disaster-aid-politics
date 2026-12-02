"""NOAA Storm Events: download yearly details files and build a slim, inflation-adjusted table.

- Downloads the newest revision (`_cYYYYMMDD`) of each year's `StormEvents_details` file to
  data/raw/noaa/. NCEI keeps older revisions in the same folder; only the newest is used.
- Parses DAMAGE_PROPERTY / DAMAGE_CROPS strings ("1.50K", "2.1M", "0", "K", "") into dollars.
  Blank means "not reported" and stays NaN, which is different from a reported 0.
- Converts dollars to 2025 dollars with annual CPI-U for the event's begin year.
- Writes data/interim/noaa_events.parquet (narrative text columns dropped).

Run with `python -m dap.ingest.noaa_storms [--start 1980 --end 2026]`.
"""

from __future__ import annotations

import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from dap.ingest.thresholds import BASE_YEAR, to_real

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw" / "noaa"
OUT = ROOT / "data" / "interim" / "noaa_events.parquet"
MANIFEST = RAW / "manifest.json"
INDEX_URL = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"
FILE_RE = re.compile(r"StormEvents_details-ftp_v1\.0_d(\d{4})_c(\d{8})\.csv\.gz")

KEEP = [
    "EVENT_ID", "EPISODE_ID", "STATE", "STATE_FIPS", "YEAR", "BEGIN_YEARMONTH", "BEGIN_DAY",
    "END_YEARMONTH", "END_DAY", "EVENT_TYPE", "CZ_TYPE", "CZ_FIPS", "CZ_NAME", "WFO",
    "INJURIES_DIRECT", "INJURIES_INDIRECT", "DEATHS_DIRECT", "DEATHS_INDIRECT",
    "DAMAGE_PROPERTY", "DAMAGE_CROPS", "MAGNITUDE", "MAGNITUDE_TYPE", "FLOOD_CAUSE", "CATEGORY",
    "TOR_F_SCALE", "BEGIN_LAT", "BEGIN_LON", "SOURCE", "DATA_SOURCE",
]
MULT = {"": 1.0, "H": 1e2, "K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}
DAMAGE_RE = re.compile(r"^\s*([0-9]*\.?[0-9]*)\s*([HKMBT]?)\s*$", re.IGNORECASE)


def parse_damage(s) -> pd.Series:
    """'1.50K' -> 1500.0; 'K' or '0K' -> 0.0; '' / NaN -> NaN; unparseable -> NaN."""
    s = pd.Series(s, dtype="object")
    out = np.full(len(s), np.nan)
    for i, v in enumerate(s):
        if v is None or (isinstance(v, float) and np.isnan(v)):
            continue
        m = DAMAGE_RE.match(str(v))
        if not m or (m.group(1) == "" and m.group(2) == ""):
            continue
        num = float(m.group(1)) if m.group(1) not in ("", ".") else 0.0
        out[i] = num * MULT[m.group(2).upper()]
    return pd.Series(out, index=s.index)


def list_files() -> dict[int, str]:
    """Newest revision filename for each year listed on the NCEI index page."""
    html = requests.get(INDEX_URL, timeout=60).text
    latest: dict[int, tuple[str, str]] = {}
    for y, c in FILE_RE.findall(html):
        y = int(y)
        if y not in latest or c > latest[y][0]:
            latest[y] = (c, f"StormEvents_details-ftp_v1.0_d{y}_c{c}.csv.gz")
    return {y: fn for y, (_, fn) in sorted(latest.items())}


def download(fn: str) -> Path:
    dest = RAW / fn
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    tmp = dest.with_suffix(".part")
    with requests.get(INDEX_URL + fn, stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            f.writelines(r.iter_content(1 << 20))
    tmp.rename(dest)
    return dest


def read_year(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, compression="gzip", usecols=lambda c: c in KEEP, low_memory=False,
                     dtype={"DAMAGE_PROPERTY": str, "DAMAGE_CROPS": str, "CZ_TYPE": str,
                            "TOR_F_SCALE": str, "FLOOD_CAUSE": str, "MAGNITUDE_TYPE": str,
                            "SOURCE": str, "DATA_SOURCE": str, "CATEGORY": str})
    return df


def tidy(df: pd.DataFrame) -> pd.DataFrame:
    d = df.rename(columns=str.lower)
    by, ey = d.begin_yearmonth // 100, d.end_yearmonth // 100
    d["begin_date"] = pd.to_datetime({"year": by, "month": d.begin_yearmonth % 100, "day": d.begin_day},
                                     errors="coerce")
    d["end_date"] = pd.to_datetime({"year": ey, "month": d.end_yearmonth % 100, "day": d.end_day},
                                   errors="coerce")
    d["dmg_property"] = parse_damage(d.damage_property).to_numpy()
    d["dmg_crops"] = parse_damage(d.damage_crops).to_numpy()
    d["dmg_property_reported"] = d.dmg_property.notna()
    year = d.begin_date.dt.year.fillna(d.year).astype(int)
    d[f"dmg_property_{BASE_YEAR}"] = to_real(d.dmg_property.to_numpy(), year.to_numpy())
    d[f"dmg_crops_{BASE_YEAR}"] = to_real(d.dmg_crops.to_numpy(), year.to_numpy())
    d[f"dmg_total_{BASE_YEAR}"] = d[[f"dmg_property_{BASE_YEAR}", f"dmg_crops_{BASE_YEAR}"]].sum(
        axis=1, min_count=1)
    d["deaths"] = d.deaths_direct.fillna(0) + d.deaths_indirect.fillna(0)
    d["injuries"] = d.injuries_direct.fillna(0) + d.injuries_indirect.fillna(0)
    d["state_fips"] = d.state_fips.astype("Int64")
    d["cz_fips"] = d.cz_fips.astype("Int64")
    d["state"] = d.state.str.upper().str.strip()
    return d.drop(columns=["begin_yearmonth", "begin_day", "end_yearmonth", "end_day",
                           "deaths_direct", "deaths_indirect", "injuries_direct", "injuries_indirect"])


def build(start: int = 1980, end: int = 2026, workers: int = 4) -> pd.DataFrame:
    RAW.mkdir(parents=True, exist_ok=True)
    files = {y: fn for y, fn in list_files().items() if start <= y <= end}
    missing = sorted(set(range(start, end + 1)) - set(files))
    if missing:
        raise LookupError(f"no NOAA details file for years {missing}")
    with ThreadPoolExecutor(workers) as ex:
        paths = dict(zip(files, ex.map(download, files.values()), strict=True))
    frames, log = [], {}
    for y, p in paths.items():
        df = read_year(p)
        frames.append(df)
        log[y] = {"file": p.name, "rows": len(df), "bytes": p.stat().st_size}
        print(f"  {y}: {len(df):,} events  ({p.stat().st_size / 1e6:.1f} MB)")
    d = tidy(pd.concat(frames, ignore_index=True))
    if d.event_id.duplicated().any():
        raise ValueError("duplicate EVENT_IDs across years")
    MANIFEST.write_text(json.dumps({"retrieved": datetime.now(UTC).isoformat(timespec="seconds"),
                                    "index": INDEX_URL, "years": log}, indent=2))
    return d


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1980)
    ap.add_argument("--end", type=int, default=2026)
    a = ap.parse_args(argv)
    d = build(a.start, a.end)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    d.to_parquet(OUT, index=False)
    print(f"{len(d):,} events -> {OUT} ({OUT.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
