"""Offline tests for the OpenFEMA downloader (no network), plus checks on downloaded files."""

import json

import pandas as pd
import pytest

from dap.ingest import openfema as of

DS = of.Dataset("Fake", "v1", "test")


class FakeSession:
    """Serves `n` records in pages, like the OpenFEMA API."""

    def __init__(self, n, report=None, dup=False):
        self.n, self.report, self.dup, self.calls = n, report if report is not None else n, dup, []

    def get(self, url, params, timeout):
        self.calls.append(params)
        skip, top = params["$skip"], params["$top"]
        ids = list(range(skip, min(skip + top, self.n)))
        if self.dup and skip > 0:
            ids = [0] + ids[1:]
        body = {"metadata": {"count": self.report}, "Fake": [{"id": i, "v": i * 2} for i in ids]}

        class R:
            status_code = 200

            def raise_for_status(self):
                pass

            def json(self):
                return body
        return R()


def test_fetch_pages_until_count():
    s = FakeSession(25)
    df = of.fetch(DS, s, page_size=10, progress=False)
    assert len(df) == 25 and df.id.is_unique
    assert [c["$skip"] for c in s.calls] == [0, 10, 20]
    assert all(c["$orderby"] == DS.key for c in s.calls)


def test_fetch_raises_on_count_mismatch():
    with pytest.raises(ValueError, match="API reports"):
        of.fetch(DS, FakeSession(25, report=30), page_size=10, progress=False)


def test_fetch_raises_on_duplicate_ids():
    with pytest.raises(ValueError, match="duplicate"):
        of.fetch(DS, FakeSession(25, dup=True), page_size=10, progress=False)


def test_ingest_uses_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(of, "RAW", tmp_path)
    monkeypatch.setattr(of, "MANIFEST", tmp_path / "manifest.json")
    cat = {"lastRefresh": "2026-11-18", "recordCount": 2}
    monkeypatch.setattr(of, "catalog", lambda ds, s=None: cat)
    calls = []
    monkeypatch.setattr(of, "download_full",
                        lambda ds, dest, s=None: calls.append(1) or pd.DataFrame({"id": [1, 2]}))
    of.ingest(DS)
    of.ingest(DS)
    assert len(calls) == 1
    m = json.loads((tmp_path / "manifest.json").read_text())["Fake"]
    assert m["rows"] == 2 and m["method"] == "full_file" and m["warnings"] == []
    cat["lastRefresh"] = "2026-12-01"
    of.ingest(DS)
    assert len(calls) == 2


def test_validate_count_and_duplicates():
    df = pd.DataFrame({"id": [1, 1, 2]})
    with pytest.raises(ValueError, match="recordCount"):
        of.validate(DS, df, 4)
    assert of.validate(DS, df, 3) == ["1 duplicate id values in FEMA's export (kept as published)"]
    assert of.validate(DS, pd.DataFrame({"x": [1]}), 1) == ["key column 'id' missing"]


# --- checks on the real downloads (skipped until `make ingest-fema` has run) ---

needs_data = pytest.mark.skipif(not of.MANIFEST.exists(), reason="run make ingest-fema first")


@needs_data
@pytest.mark.parametrize("ds", of.DATASETS, ids=lambda d: d.name)
def test_downloaded_rows_match_manifest(ds):
    m = json.loads(of.MANIFEST.read_text())
    assert ds.name in m
    n = pd.read_parquet(of.RAW / f"{ds.name}.parquet", columns=[ds.key]).shape[0]
    assert n == m[ds.name]["rows"] > 0
