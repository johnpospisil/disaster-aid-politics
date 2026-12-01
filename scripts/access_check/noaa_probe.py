import re
import sys
from pathlib import Path

import pandas as pd
import requests

OUT = Path(sys.argv[1])
U = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"
html = requests.get(U, timeout=60).text
files = sorted(set(re.findall(r"StormEvents_details-ftp_v1\.0_d(\d{4})_c(\d{8})\.csv\.gz", html)))
latest = {}
for y, c in files:
    latest[y] = max(latest.get(y, c), c)
print("years:", min(latest), "-", max(latest), "n=", len(latest),
      "| years with >1 revision:", [y for y in latest if sum(1 for a, _ in files if a == y) > 1])
fn = f"StormEvents_details-ftp_v1.0_d2024_c{latest['2024']}.csv.gz"
p = OUT / fn
p.write_bytes(requests.get(U + fn, timeout=300).content)
df = pd.read_csv(p, low_memory=False)
print(fn, df.shape)
print("columns:", list(df.columns))
for c in ["DAMAGE_PROPERTY", "DAMAGE_CROPS"]:
    s = df[c]
    print(f"\n{c}: null {s.isna().mean():.1%}; suffixes:",
          s.dropna().astype(str).str[-1].value_counts().to_dict())
    print("  examples:", s.dropna().astype(str).sample(12, random_state=0).tolist())
print("\nCZ_TYPE:", df.CZ_TYPE.value_counts().to_dict())
print("EVENT_TYPE top:", df.EVENT_TYPE.value_counts().head(10).to_dict())
print("episodes:", df.EPISODE_ID.nunique(), "events:", df.EVENT_ID.nunique())
