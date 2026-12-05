import re
from html.parser import HTMLParser

import pandas as pd
import pytest

from dap import release as rl
from dap import site as st
from dap.build import politics as po

DS = rl.OUT / f"{rl.NAME}.parquet"
needs_build = pytest.mark.skipif(not po.OUT.exists(), reason="run make build first")
needs_dataset = pytest.mark.skipif(not DS.exists(), reason="run make dataset first")


@needs_build
def test_codebook_documents_every_column_in_order():
    d = pd.read_parquet(po.OUT)
    assert list(rl.CODEBOOK) == list(d.columns)
    assert all(g in {"Request", "Damage", "Aid", "Politics"} and len(t) > 10 for g, t in rl.CODEBOOK.values())


@needs_build
def test_no_president_before_carter():
    d = pd.read_parquet(po.OUT)
    early = d[d.decision_date < "1977-01-20"]
    assert len(early) > 900 and early.president.isna().all() and early.admin.isna().all()
    assert early.gov_copartisan.isna().all() and early.sen_copartisan.isna().all()
    assert not early.state_won_by_pres_party.fillna(False).any()
    assert d.loc[d.decision_date >= "1977-01-20", "admin"].notna().all()


@needs_build
@needs_dataset
def test_release_files_match_the_analysis_table():
    src = pd.read_parquet(po.OUT)
    for d in [pd.read_parquet(DS), pd.read_csv(rl.OUT / f"{rl.NAME}.csv")]:
        assert d.shape == src.shape and list(d.columns) == list(src.columns)
        assert d.request_number.tolist() == src.request_number.tolist()
        assert d.outcome.value_counts().to_dict() == src.outcome.value_counts().to_dict()
        assert d.pa_fed_2025.sum() == pytest.approx(src.pa_fed_2025.sum(), rel=1e-9)
        assert d.noaa_dmg_2025.sum() == pytest.approx(src.noaa_dmg_2025.sum(), rel=1e-9)
    cb = pd.read_csv(rl.OUT / "codebook.csv")
    assert cb.column.tolist() == list(src.columns)
    assert (cb.non_missing == src.notna().sum().to_numpy()).all()


@needs_dataset
def test_sample_filters_in_the_readme_reproduce_the_model_samples():
    d = pd.read_parquet(DS)
    filters = dict(rl.SAMPLES)
    q = re.search(r"`([^`]+)`", filters["Approval models (1996–2026)"]).group(1)
    assert len(d.query(q)) == 2052
    q = re.search(r"`([^`]+)`", filters["Aid amounts (PPML, 1999–2026)"]).group(1)
    assert len(d.query(q)) == 1392


@needs_dataset
def test_landing_page_counts_match_the_data():
    d = pd.read_parquet(DS)
    page = (st.ROOT / "site" / "index.html").read_text()
    figs = dict(re.findall(r"<b>([^<]+)</b><span>([^<]+)</span>", page))
    assert figs["4,914"].startswith("requests") and len(d) == 4914
    assert figs["1,303"].startswith("of them turned down") and (d.outcome == "denied").sum() == 1303
    assert figs["9"].startswith("administrations") and d.admin.nunique() == 9
    assert figs["26 Nov 2026"] == "last decision in the data" and d.decision_date.max() == pd.Timestamp("2026-11-26")


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in ("href", "src"):
            if tag in {"a", "img"} and a.get(k):
                self.links.append(a[k])


@pytest.mark.skipif(not (st.ROOT / "report" / "index.html").exists() or not DS.exists(),
                    reason="run make report and make dataset first")
def test_site_builds_and_every_local_link_resolves(tmp_path):
    out = tmp_path / "_site"
    st.build(out)
    pages = [out / "index.html", out / "data" / "index.html"]
    for page in pages:
        p = _Links()
        p.feed(page.read_text())
        local = [u for u in p.links if not re.match(r"[a-z]+:|#", u)]
        assert local, page
        for u in local:
            target = (page.parent / u.split("#")[0]).resolve()
            if u.endswith("/") or target.is_dir():
                target = target / "index.html"
            assert target.exists(), f"{page.relative_to(out)} -> {u}"
    assert (out / "explorer" / "data.json").exists() and (out / ".nojekyll").exists()
