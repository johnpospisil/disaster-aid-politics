import re
import sys
from io import BytesIO
from pathlib import Path

import pandas as pd
import requests

OUT = Path(sys.argv[1])
U = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"
html = requests.get(U, timeout=60).text
files = re.findall(r"StormEvents_details-ftp_v1\.0_d(\d{4})_c(\d{8})\.csv\.gz", html)
latest = {}
for y, c in files:
    latest[y] = max(latest.get(y, c), c)
for y in ["1985", "1995", "1996"]:
    fn = f"StormEvents_details-ftp_v1.0_d{y}_c{latest[y]}.csv.gz"
    df = pd.read_csv(BytesIO(requests.get(U + fn, timeout=300).content), low_memory=False, compression="gzip",
                     usecols=["EVENT_TYPE", "DAMAGE_PROPERTY", "CZ_TYPE"])
    print(y, len(df), "event types:", df.EVENT_TYPE.nunique(), sorted(df.EVENT_TYPE.unique())[:12],
          "| prop dmg null:", f"{df.DAMAGE_PROPERTY.isna().mean():.0%}", "| CZ:", df.CZ_TYPE.value_counts().to_dict())

# Federal Register: per capita indicator notices
r = requests.get("https://www.federalregister.gov/api/v1/documents.json", params={
    "conditions[term]": '"per capita indicator" "Public Assistance"',
    "conditions[agencies][]": "federal-emergency-management-agency",
    "per_page": 100, "order": "oldest",
    "fields[]": ["title", "publication_date", "document_number", "html_url"]}, timeout=60).json()
print("\nFederal Register hits:", r.get("count"))
for d in r.get("results", []):
    if "per capita" in d["title"].lower() or "indicator" in d["title"].lower():
        print(d["publication_date"], d["document_number"], d["title"][:110])
