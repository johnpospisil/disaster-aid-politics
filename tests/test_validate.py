import pytest

from dap import validate as va
from dap.build import politics as po

pytestmark = pytest.mark.skipif(not (po.OUT.exists() and (va.T / "p13_adjusted_approval.csv").exists()),
                                reason="run make build, make models and make figures first")

# Reviewed in P24: each is a negation, a quotation with attribution, or a statistical term.
ALLOWED = {("report/index.qmd", "favoring"), ("report/index.qmd", "politicization"), ("report/index.qmd", "bias")}


@pytest.fixture(scope="module")
def res():
    return va.run()


def test_every_report_claim_matches_the_outputs(res):
    t = res["claims"]
    bad = t.loc[~t.ok, ["id", "text", "reported", "recomputed"]]
    assert bad.empty, bad.to_string()
    assert len(t) >= 100 and (t.source == "independent").sum() >= 25


def test_every_administration_covered_in_every_by_admin_output(res):
    c = res["coverage"]
    assert c.ok.all(), c[~c.ok].to_string()


def test_no_unreviewed_intent_language(res):
    lang = res["language"]
    hits = {(f, w.lower()) for f, w in zip(lang.file, lang.word, strict=True)}
    assert hits <= ALLOWED, hits - ALLOWED


def test_report_has_no_hard_coded_stale_values():
    txt = va.REPORT.read_text()
    for stale in ["$1.97", "69–83%", "52% vs 86%", "71% vs 90%", "177 tests"]:
        assert stale not in txt, stale
