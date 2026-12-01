"""Download OpenFEMA datasets to data/raw/openfema/ as parquet.

Each dataset is fetched as FEMA's full-file parquet export (one request) and checked against
the catalog's `recordCount`. `--paged` pages through the API instead (sorted by a unique key),
which is slower; it is kept as a fallback. A
dataset is cached: it is downloaded again only if FEMA's `lastRefresh` has changed or the
file is missing. Every download is logged in `data/raw/openfema/manifest.json`.

Usage:
    python -m dap.ingest.openfema              # all datasets
    python -m dap.ingest.openfema DeclarationDenials --force
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

BASE = "https://www.fema.gov/api/open"
RAW = Path(__file__).resolve().parents[3] / "data" / "raw" / "openfema"
MANIFEST = RAW / "manifest.json"
PAGE = 10_000


@dataclass(frozen=True)
class Dataset:
    name: str
    version: str
    purpose: str
    key: str = "id"  # unique field used for stable paging


DATASETS = [
    Dataset("DisasterDeclarationsSummaries", "v2", "approved declarations (declaration × area)"),
    Dataset("FemaWebDisasterDeclarations", "v1", "approved declarations (one row per declaration)"),
    Dataset("DeclarationDenials", "v1", "denied requests (turndowns)"),
    Dataset("PublicAssistanceFundedProjectsDetails", "v2", "PA projects and obligated dollars",
            key="hash"),
    Dataset("HousingAssistanceOwners", "v2", "IA housing assistance, owners (disaster × zip)"),
    Dataset("HousingAssistanceRenters", "v2", "IA housing assistance, renters (disaster × zip)"),
]
BY_NAME = {d.name: d for d in DATASETS}


def _get(session: requests.Session, url: str, params: dict, tries: int = 5) -> dict:
    for attempt in range(tries):
        try:
            r = session.get(url, params=params, timeout=180)
            if r.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"{r.status_code}", response=r)
            r.raise_for_status()
            return r.json()
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError):
            if attempt == tries - 1:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def catalog(ds: Dataset, session: requests.Session | None = None) -> dict:
    """FEMA's catalog entry for a dataset: lastRefresh, recordCount and full-file links."""
    s = session or requests.Session()
    j = _get(s, f"{BASE}/v1/DataSets", {"$filter": f"name eq '{ds.name}' and version eq {ds.version[1:]}"})
    rows = j.get("DataSets", [])
    if not rows:
        raise LookupError(f"{ds.name} {ds.version} not in the OpenFEMA catalog")
    return rows[0]


def last_refresh(ds: Dataset, session: requests.Session | None = None) -> str | None:
    return catalog(ds, session).get("lastRefresh")


def download_full(ds: Dataset, dest: Path, session: requests.Session | None = None) -> pd.DataFrame:
    """Download FEMA's full-file parquet export of a dataset (one request) to `dest`."""
    s = session or requests.Session()
    url = f"{BASE}/{ds.version}/{ds.name}.parquet"
    tmp = dest.with_suffix(".part")
    for attempt in range(5):
        try:
            with s.get(url, stream=True, timeout=600) as r:
                r.raise_for_status()
                with open(tmp, "wb") as f:
                    f.writelines(r.iter_content(1 << 20))
            break
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError):
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)
    df = pd.read_parquet(tmp)
    tmp.unlink()
    return df


def fetch(ds: Dataset, session: requests.Session | None = None, page_size: int = PAGE,
          progress: bool = True) -> pd.DataFrame:
    """Download every record of a dataset page by page through the API (fallback path)."""
    s = session or requests.Session()
    url = f"{BASE}/{ds.version}/{ds.name}"
    rows: list[dict] = []
    skip, total = 0, None
    while True:
        j = _get(s, url, {"$top": page_size, "$skip": skip, "$orderby": ds.key,
                          "$inlinecount": "allpages" if total is None else "none"})
        if total is None:
            total = j["metadata"]["count"]
        batch = j[ds.name]
        rows.extend(batch)
        skip += len(batch)
        if progress:
            print(f"\r  {ds.name}: {skip:,}/{total:,}", end="", flush=True)
        if not batch or skip >= total:
            break
    if progress:
        print()
    df = pd.DataFrame(rows)
    if len(df) != total:
        raise ValueError(f"{ds.name}: got {len(df):,} rows, API reports {total:,}")
    if ds.key in df and df[ds.key].duplicated().any():
        raise ValueError(f"{ds.name}: duplicate {ds.key} values across pages")
    return df


def validate(ds: Dataset, df: pd.DataFrame, record_count: int | None) -> list[str]:
    """Check a download against the catalog. Raises on a row-count mismatch; returns warnings."""
    if record_count is not None and len(df) != record_count:
        raise ValueError(f"{ds.name}: got {len(df):,} rows, catalog recordCount is {record_count:,}")
    warnings = []
    if ds.key not in df:
        warnings.append(f"key column {ds.key!r} missing")
    elif (n := int(df[ds.key].duplicated().sum())) > 0:
        warnings.append(f"{n:,} duplicate {ds.key} values in FEMA's export (kept as published)")
    return warnings


def _load_manifest() -> dict:
    return json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}


def ingest(ds: Dataset, force: bool = False, paged: bool = False) -> Path:
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / f"{ds.name}.parquet"
    manifest = _load_manifest()
    s = requests.Session()
    cat = catalog(ds, s)
    refresh = cat.get("lastRefresh")
    prev = manifest.get(ds.name, {})
    if not force and out.exists() and prev.get("lastRefresh") == refresh:
        print(f"  {ds.name}: cached (lastRefresh {refresh})")
        return out
    t0 = time.time()
    df = fetch(ds, s) if paged else download_full(ds, out, s)
    warnings = validate(ds, df, cat.get("recordCount"))
    df.to_parquet(out, index=False)
    manifest[ds.name] = {
        "version": ds.version, "purpose": ds.purpose,
        "url": f"{BASE}/{ds.version}/{ds.name}" + ("" if paged else ".parquet"),
        "method": "api_paged" if paged else "full_file",
        "lastRefresh": refresh, "retrieved": datetime.now(UTC).isoformat(timespec="seconds"),
        "rows": len(df), "catalog_recordCount": cat.get("recordCount"),
        "warnings": warnings, "columns": list(df.columns),
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2))
    msg = f"  {ds.name}: {len(df):,} rows -> {out.name} ({time.time() - t0:.0f}s)"
    print(msg + "".join(f"\n    WARNING: {w}" for w in warnings))
    return out


def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(RAW / f"{name}.parquet")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("names", nargs="*", help="datasets to fetch (default: all)")
    ap.add_argument("--force", action="store_true", help="ignore the cache")
    ap.add_argument("--paged", action="store_true", help="page through the API instead of the full-file export")
    a = ap.parse_args(argv)
    for n in a.names or [d.name for d in DATASETS]:
        ingest(BY_NAME[n], force=a.force, paged=a.paged)


if __name__ == "__main__":
    main()
