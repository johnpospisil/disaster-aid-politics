"""Annual declaration counts from the request panel vs. FEMA's and CRS's published figures."""

from pathlib import Path

import pandas as pd
import pytest

from dap.build import requests as rq
from dap.ingest import openfema as of

REF = Path(__file__).resolve().parents[1] / "data" / "reference" / "fema_published_counts.csv"
pytestmark = pytest.mark.skipif(not of.MANIFEST.exists(), reason="run make ingest-fema first")


@pytest.fixture(scope="module")
def counts():
    p = rq.build()
    a = p[p.outcome == "approved"]
    cal = a.groupby([a.decision_date.dt.year, "request_type"]).size().unstack(fill_value=0)
    fy = a.groupby(["decision_fy", "request_type"]).size().unstack(fill_value=0)
    return {"calendar": cal, "fiscal": fy}


PUB = pd.read_csv(REF)


@pytest.mark.parametrize("row", PUB.to_dict("records"),
                         ids=[f"{r.measure}-{r.request_type}-{r.period_start}-{r.period_end}" for r in PUB.itertuples()])
def test_matches_published(counts, row):
    t = counts[row["year_basis"]]
    cols = row["request_type"].split("+")
    s = t[cols].sum(axis=1).reindex(range(row["period_start"], row["period_end"] + 1), fill_value=0)
    if row["measure"] == "count":
        assert abs(s.sum() - row["value"]) <= row["tolerance"], f"ours {s.sum()} vs published {row['value']}"
    else:
        ours = s.mean()
        assert abs(ours - row["value"]) / row["value"] <= row["tolerance"], f"ours {ours:.1f} vs published {row['value']}"


def test_fema_table_matches_exactly(counts):
    f = PUB[PUB.source.str.startswith("FEMA")]
    assert len(f) == 20 and (f.tolerance == 0).all()
