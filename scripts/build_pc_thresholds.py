"""Rebuild data/reference/pc_thresholds.csv from Federal Register notices.

FEMA's PA per-capita impact indicators (44 CFR 206.48) are set each fiscal year by a Federal
Register notice (statewide and countywide). This script finds those notices through the
Federal Register API, pulls the dollar value from each notice's text, and adds the values
from before FY2002, which come from rule text rather than yearly notices.

Usage: uv run python scripts/build_pc_thresholds.py
"""

import re
from pathlib import Path

import pandas as pd
import requests

API = "https://www.federalregister.gov/api/v1/documents.json"
OUT = Path(__file__).resolve().parents[1] / "data" / "reference" / "pc_thresholds.csv"
VALUE_RE = re.compile(
    r"per capita impact indicator (?:will be |will |to )?(?:be )?"
    r"(?:increased|decreased|remain|increasing|decreasing)?[^$]{0,60}?\$(\d+\.\d\d)"
    r"|(?:increas|decreas|adjust|remain)\w*[^$]{0,200}?(?:to|at) \$(\d+\.\d\d)"
)
EFF_RE = re.compile(r"(declared|with an incident start date) on or after (October \d{1,2}, \d{4})")

# Values that do not come from a yearly notice. The rule text is quoted in DATA.md.
MANUAL = [
    # 64 FR 47697 (1999-09-01) final rule: "$1 per capita ... in use without change for the past
    # fifteen years"; the commenters refer to "1985 dollars". Inflation adjustment starts after this rule.
    *[{"fiscal_year": fy, "kind": "statewide", "value": 1.00, "effective_date": None,
       "citation": "64 FR 47697", "document_number": "99-22510",
       "url": "https://www.federalregister.gov/documents/1999/09/01/99-22510/"
              "disaster-assistance-factors-considered-when-evaluating-a-governors-request-for-a-major-disaster",
       "source_type": "rule_narrative", "applies_by": "declaration_date"} for fy in range(1986, 2001)],
    # 65 FR 61170 (2000-10-16) "Notice of Adjustment of Disaster Grant Amounts": statewide only.
    {"fiscal_year": 2001, "kind": "statewide", "value": 1.04, "effective_date": "2000-10-01",
     "citation": "65 FR 61170", "document_number": "00-26536",
     "url": "https://www.federalregister.gov/documents/2000/10/16/00-26536/"
            "notice-of-adjustment-of-disaster-grant-amounts",
     "source_type": "fr_notice", "applies_by": "declaration_date"},
]


def find_notices() -> list[dict]:
    docs: dict[str, dict] = {}
    for term in ['"per capita impact indicator"', '"statewide per capita"']:
        page = 1
        while True:
            r = requests.get(API, params={
                "conditions[term]": term,
                "conditions[agencies][]": "federal-emergency-management-agency",
                "per_page": 100, "page": page, "order": "oldest",
                "fields[]": ["title", "publication_date", "document_number", "html_url",
                             "raw_text_url", "citation"]}, timeout=60)
            r.raise_for_status()
            j = r.json()
            for d in j.get("results", []):
                if "impact indicator" in d["title"].lower():
                    docs[d["document_number"]] = d
            if not j.get("next_page_url"):
                break
            page += 1
    return sorted(docs.values(), key=lambda d: d["publication_date"])


def parse(d: dict) -> dict:
    txt = requests.get(d["raw_text_url"], timeout=60).text
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", txt))
    body = txt[txt.find("SUPPLEMENTARY"):] or txt
    m = VALUE_RE.search(body)
    e = EFF_RE.search(txt)
    if not (m and e):
        raise ValueError(f"could not parse {d['document_number']}")
    eff = pd.Timestamp(e.group(2))
    return {
        "fiscal_year": eff.year + 1 if eff.month >= 10 else eff.year,
        "kind": "statewide" if "statewide" in d["title"].lower() else "countywide",
        "value": float(m.group(1) or m.group(2)),
        "effective_date": eff.date().isoformat(),
        "citation": d["citation"],
        "document_number": d["document_number"],
        "url": d["html_url"],
        "source_type": "fr_notice",
        "applies_by": "declaration_date" if e.group(1) == "declared" else "incident_start_date",
        "publication_date": d["publication_date"],
    }


def main() -> None:
    rows = [parse(d) for d in find_notices()]
    df = pd.concat([pd.DataFrame(MANUAL), pd.DataFrame(rows)], ignore_index=True)
    dup = df.duplicated(["fiscal_year", "kind"], keep=False)
    if dup.any():
        raise ValueError(f"duplicate FY/kind rows:\n{df[dup]}")
    df = df.sort_values(["kind", "fiscal_year"])
    cols = ["fiscal_year", "kind", "value", "effective_date", "applies_by", "publication_date", "citation",
            "document_number", "source_type", "url"]
    df[cols].to_csv(OUT, index=False)
    print(f"wrote {len(df)} rows to {OUT}")
    print(df.pivot(index="fiscal_year", columns="kind", values="value").to_string())


if __name__ == "__main__":
    main()
