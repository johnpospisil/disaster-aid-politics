"""P02 access probe: pull samples from OpenFEMA and profile them."""
import json
import sys
from pathlib import Path

import pandas as pd
import requests

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
B = "https://www.fema.gov/api/open"


def pull(entity, version, flt=None, select=None, cap=None):
    rows, skip = [], 0
    while True:
        p = {"$top": 10000, "$skip": skip, "$inlinecount": "allpages"}
        if flt:
            p["$filter"] = flt
        if select:
            p["$select"] = select
        r = requests.get(f"{B}/{version}/{entity}", params=p, timeout=120)
        r.raise_for_status()
        j = r.json()
        batch = j[entity]
        rows += batch
        total = j["metadata"]["count"]
        skip += len(batch)
        if not batch or skip >= total or (cap and skip >= cap):
            break
    df = pd.DataFrame(rows)
    df.to_parquet(OUT / f"{entity}.parquet")
    print(f"{entity}: {len(df)} rows of {total} matching")
    return df


# 1. Denials: full
den = pull("DeclarationDenials", "v1")
den["req"] = pd.to_datetime(den.declarationRequestDate, errors="coerce", utc=True)
print("denials by request type:\n", den.declarationRequestType.value_counts())
print("status:\n", den.currentRequestStatus.value_counts())
print("bad dates:", den[den.req.isna() | (den.req.dt.year < 1950)][
    ["declarationRequestNumber", "declarationRequestDate", "stateAbbreviation"]])
yr = den.req.dt.year
print("denials per year (Major Disaster):\n",
      den[den.declarationRequestType == "Major Disaster"].groupby(yr).size().to_string())
print("null rates:\n", den.isna().mean().round(3).to_string())

# 2. Declarations summaries: full (70k rows) — small enough
dds = pull("DisasterDeclarationsSummaries", "v2")
print("columns:", list(dds.columns))
dds["dd"] = pd.to_datetime(dds.declarationDate, utc=True)
dr = dds[dds.declarationType == "DR"].drop_duplicates("disasterNumber")
print("DR declarations per year:\n", dr.groupby(dr.dd.dt.year).size().to_string())
print("unique disasters by type:", dds.drop_duplicates("disasterNumber").declarationType.value_counts().to_dict())
print("declarationRequestNumber null rate:", dds.declarationRequestNumber.isna().mean())

# 3. PA funded projects details: sample year (declared 2024)
pa = pull("PublicAssistanceFundedProjectsDetails", "v2",
          flt="declarationDate ge '2024-01-01T00:00:00.000z' and declarationDate lt '2025-01-01T00:00:00.000z'")
print("PA columns:", list(pa.columns))
print("PA 2024: disasters", pa.disasterNumber.nunique(), "federal share $",
      round(pa.federalShareObligated.sum() / 1e9, 2), "bn")

# 4. IA: Housing Assistance Owners (county-level summary) for 2024 disasters
dn24 = sorted(dr[dr.dd.dt.year == 2024].disasterNumber.unique())
ia = pull("HousingAssistanceOwners", "v2", flt=f"disasterNumber ge {min(dn24)} and disasterNumber le {max(dn24)}")
print("IA owners columns:", list(ia.columns))
print("IA owners 2024: disasters", ia.disasterNumber.nunique(), "approved $",
      round(ia.totalApprovedIhpAmount.sum() / 1e9, 2), "bn")
(OUT / "dn24.json").write_text(json.dumps({"dn24": [int(x) for x in dn24]}))
