"""Political data: presidential margins, presidents, governors, Senate delegations and committees.

Outputs (data/interim/):
- pres_margins.parquet: state × presidential election year 1976–2024 (MEDSL). Margin = (D − R) / total
  votes × 100, summing each major candidate's votes across all ballot lines (e.g. NY fusion lines).
- governors.parquet: state × [start, end) intervals with governor and party (D/R/I).
  1980–2011: Correlates of State Policy (CSPP v2.6, `govparty_c`, one value per calendar year).
  2012–2026: Wikidata terms (P39 with dates) and party (P102 with dates), plus cited overrides in
  data/reference/governor_party_overrides.csv. DC: the mayor (Democrat throughout 1975–2026).
- senate_delegation.parquet: state × Congress counts of senators by party (Voteview; anyone who
  served in that Congress, so a mid-Congress replacement adds a row).
- senate_committees.parquet: state × Congress flags for any senator from the state serving on
  Appropriations, (Homeland Security and) Governmental Affairs, or Environment and Public Works.
  103rd–115th: Stewart & Woon assignments; 116th–119th: unitedstates/congress-legislators snapshots
  (committee-membership-current.yaml as of mid-first-session). Before the 103rd: not available (NaN).

Presidents come from data/reference/presidents.csv. Run with `python -m dap.ingest.elections`.
"""

from __future__ import annotations

import hashlib
import io
import json
import tempfile
from pathlib import Path

import certifi
import pandas as pd
import requests
import yaml

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw" / "elections"
INTERIM = ROOT / "data" / "interim"
REF = ROOT / "data" / "reference"
UA = {"User-Agent": "dap-research/0.1 (academic project)"}

MEDSL_FILE_ID = 13887042  # 1976-2024-president.csv, MEDSL U.S. President 1976–2024, doi:10.7910/DVN/42MVDX
VOTEVIEW = "https://voteview.com/static/data/out/members/HSall_members.csv"
CSPP = "https://ippsr.msu.edu/sites/default/files/cspp/correlates2-6.csv"
# ippsr.msu.edu does not send its intermediate certificate, so strict TLS verification fails. The missing
# intermediate (Sectigo Public Server Authentication CA DV R36, from the AIA URL in the site certificate,
# http://crt.sectigo.com/SectigoPublicServerAuthenticationCADVR36.crt) is added to certifi's bundle, and
# the file is pinned by SHA-256 so a rebuild uses exactly the bytes this release was built from.
CSPP_INTERMEDIATE = REF / "certs" / "sectigo_dv_r36.pem"
CSPP_SHA256 = "2d1afcf52987c40a134d4661f71c225e74e329ad1780775ea2c6ffdbca75e362"
STEWART_SENATE = "http://web.mit.edu/cstewart/www/data/senate_assignments_103-115-3.xls"
LEGISLATORS = "unitedstates/congress-legislators"
SNAPSHOTS = {116: "2019-06-01", 117: "2021-06-01", 118: "2023-06-01", 119: "2025-06-01"}

# Stewart committee codes -> our flags; congress-legislators thomas ids -> same flags
# 321 and 380 appear once each under these names but mostly code other committees, so they are excluded
STEWART_CODES = {306: "approps", 344: "hsgac", 332: "epw"}
THOMAS_IDS = {"SSAP": "approps", "SSGA": "hsgac", "SSEV": "epw"}

GOV_PARTY_MAP = {
    "Democratic Party": "D", "Minnesota Democratic–Farmer–Labor Party": "D", "Iowa Democratic Party": "D",
    "North Dakota Democratic-Nonpartisan League Party": "D", "Democratic Party of Oregon": "D",
    "Alaska Democratic Party": "D", "Republican Party": "R", "Republican Party of Minnesota": "R",
    "independent politician": "I", "Alaskan Independence Party": "I",
    "Independence Party of Minnesota": "I", "Reform Party of the United States of America": "I",
}
STATE_ABBR = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO",
    "Connecticut": "CT", "Delaware": "DE", "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
    "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY", "North Carolina": "NC",
    "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR", "Pennsylvania": "PA",
    "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX",
    "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
    "Wisconsin": "WI", "Wyoming": "WY",
}
WIKIDATA_START = pd.Timestamp("2012-01-01")
END = pd.Timestamp("2027-01-01")


def _cached(name: str, url: str, **kw) -> bytes:
    RAW.mkdir(parents=True, exist_ok=True)
    p = RAW / name
    if not p.exists():
        r = requests.get(url, headers=UA, timeout=600, **kw)
        r.raise_for_status()
        p.write_bytes(r.content)
    return p.read_bytes()


def _ca_bundle_with(extra: Path) -> str:
    """certifi's CA bundle plus one extra certificate, as a temporary file for `requests(verify=...)`."""
    with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as f:
        f.write(Path(certifi.where()).read_text() + "\n" + extra.read_text())
    return f.name


def _cspp_raw() -> bytes:
    raw = _cached("correlates2-6.csv", CSPP, verify=_ca_bundle_with(CSPP_INTERMEDIATE))
    digest = hashlib.sha256(raw).hexdigest()
    if digest != CSPP_SHA256:
        raise ValueError(f"CSPP file changed: sha256 {digest}, expected {CSPP_SHA256}. Check the new version "
                         "before updating CSPP_SHA256.")
    return raw


def congress_start(congress: int) -> pd.Timestamp:
    return pd.Timestamp(f"{1787 + 2 * congress}-01-03")


# ---------- presidents ----------
def presidents() -> pd.DataFrame:
    p = pd.read_csv(REF / "presidents.csv", parse_dates=["start", "end"])
    return p


# ---------- presidential margins ----------
def pres_margins() -> pd.DataFrame:
    raw = _cached("1976-2024-president.csv", f"https://dataverse.harvard.edu/api/access/datafile/{MEDSL_FILE_ID}")
    d = pd.read_csv(io.BytesIO(raw))
    # nominee = candidate with the most D (or R) votes nationally that year
    nat = d[d.party_simplified.isin(["DEMOCRAT", "REPUBLICAN"])].groupby(
        ["year", "party_simplified", "candidate"]).candidatevotes.sum().reset_index()
    nominee = nat.sort_values("candidatevotes").groupby(["year", "party_simplified"]).tail(1)
    nom = {(r.year, r.candidate): r.party_simplified[0] for r in nominee.itertuples()}
    d["side"] = [nom.get((y, c)) for y, c in zip(d.year, d.candidate, strict=True)]
    tot = d.groupby(["year", "state_po"]).totalvotes.first()
    v = d.dropna(subset=["side"]).groupby(["year", "state_po", "side"]).candidatevotes.sum().unstack()
    out = pd.DataFrame({"dem_votes": v.D, "rep_votes": v.R, "total_votes": tot}).reset_index()
    out = out.rename(columns={"state_po": "state"})
    out["margin_dr"] = (out.dem_votes - out.rep_votes) / out.total_votes * 100
    out["dem_two_party"] = out.dem_votes / (out.dem_votes + out.rep_votes) * 100
    out["winner"] = (out.margin_dr > 0).map({True: "D", False: "R"})
    return out


# ---------- governors ----------
def governors_cspp() -> pd.DataFrame:
    raw = _cspp_raw()
    d = pd.read_csv(io.BytesIO(raw), low_memory=False, encoding="latin-1",
                    usecols=["year", "st", "govname1", "govparty_c"])
    d = d[d.year.between(1980, WIKIDATA_START.year - 1) & d.st.isin(STATE_ABBR.values())]
    d["party"] = d.govparty_c.map({1.0: "D", 0.0: "R", 0.5: "I"})
    if d.party.isna().any():
        raise ValueError(f"CSPP governor party missing: {d[d.party.isna()][['st', 'year']].values.tolist()}")
    return pd.DataFrame({"state": d.st, "governor": d.govname1, "party": d.party,
                         "start": pd.to_datetime(d.year.astype(str) + "-01-01"),
                         "end": pd.to_datetime((d.year + 1).astype(str) + "-01-01"), "source": "cspp_2.6"})


WIKIDATA_QUERY = """SELECT ?stateLabel ?person ?personLabel ?start ?end ?partyLabel ?pstart ?pend WHERE {
  ?state wdt:P31 wd:Q35657 ; wdt:P1313 ?pos .
  ?person p:P39 ?st . ?st ps:P39 ?pos ; pq:P580 ?start .
  OPTIONAL { ?st pq:P582 ?end }
  FILTER(?start >= "1970-01-01"^^xsd:dateTime || !BOUND(?end) || ?end >= "1979-01-01"^^xsd:dateTime)
  OPTIONAL { ?person p:P102 ?ps . ?ps ps:P102 ?party . OPTIONAL { ?ps pq:P580 ?pstart } OPTIONAL { ?ps pq:P582 ?pend } }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }"""


def _wikidata_rows() -> pd.DataFrame:
    p = RAW / "governors_wikidata.json"
    if not p.exists():
        r = requests.get("https://query.wikidata.org/sparql", params={"query": WIKIDATA_QUERY, "format": "json"},
                         headers=UA, timeout=300)
        r.raise_for_status()
        p.write_text(json.dumps(r.json()["results"]["bindings"]))
    b = json.loads(p.read_text())
    d = pd.DataFrame([{k: v["value"] for k, v in x.items()} for x in b])
    for c in ["start", "end", "pstart", "pend"]:
        d[c] = pd.to_datetime(d[c].str[:10], errors="coerce")
    d["state"] = d.stateLabel.map(STATE_ABBR)
    d["pcode"] = d.partyLabel.map(GOV_PARTY_MAP)
    return d


def _party_on(rows: pd.DataFrame, date: pd.Timestamp) -> str | None:
    p = rows.dropna(subset=["pcode"]).drop_duplicates(["pcode", "pstart", "pend"])
    cover = p[(p.pstart.isna() | (p.pstart <= date)) & (p.pend.isna() | (p.pend > date))]
    if cover.pcode.nunique() == 1:
        return cover.pcode.iloc[0]
    strict = cover[cover.pstart.notna() | cover.pend.notna()]
    return strict.pcode.iloc[0] if strict.pcode.nunique() == 1 else None


def governors_wikidata() -> pd.DataFrame:
    d = _wikidata_rows()
    terms = d.drop_duplicates(["state", "personLabel", "start"])[["state", "personLabel", "start"]]
    terms = terms.sort_values(["state", "start"])
    out = []
    for st, g in terms.groupby("state"):
        g = g.reset_index(drop=True)
        # each governor serves until the next one's start (end dates in Wikidata are sometimes off)
        ends = list(g.start.iloc[1:]) + [END]
        for (_, r), e in zip(g.iterrows(), ends, strict=True):
            s, e = max(r.start, WIKIDATA_START), min(e, END)
            if e <= s:
                continue
            party = _party_on(d[d.personLabel == r.personLabel], s + (e - s) / 2)
            out.append({"state": st, "governor": r.personLabel, "party": party, "start": s, "end": e,
                        "source": "wikidata"})
    w = pd.DataFrame(out)
    # cited overrides replace whatever Wikidata says for those intervals
    ov = pd.read_csv(REF / "governor_party_overrides.csv", parse_dates=["start", "end"])
    ov["start"] = ov.start.clip(lower=WIKIDATA_START)  # CSPP covers the years before 2012
    ov = ov[ov.end > ov.start]
    for (st, gov), o in ov.groupby(["state", "governor"]):
        w = w[~((w.state == st) & (w.governor == gov))]
        w = pd.concat([w, o.assign(source="override")[["state", "governor", "party", "start", "end", "source"]]])
    if w.party.isna().any():
        raise ValueError(f"unresolved governor party: {w[w.party.isna()][['state', 'governor']].values.tolist()}")
    return w


def governors() -> pd.DataFrame:
    dc = pd.DataFrame([{"state": "DC", "governor": "Mayor of the District of Columbia", "party": "D",
                        "start": pd.Timestamp("1980-01-01"), "end": END, "source": "dc_mayor_all_democratic_since_1975"}])
    g = pd.concat([governors_cspp(), governors_wikidata(), dc], ignore_index=True)
    return g.sort_values(["state", "start"]).reset_index(drop=True)


def governor_party_on(gov: pd.DataFrame, state: pd.Series, date: pd.Series) -> pd.Series:
    """Party of the governor in office in `state` on `date` (vectorised interval lookup)."""
    q = pd.DataFrame({"state": state.to_numpy(), "date": pd.to_datetime(date).to_numpy(), "_i": range(len(state))})
    q = q.dropna(subset=["date"]).sort_values("date")
    g = gov.sort_values("start")
    m = pd.merge_asof(q, g[["state", "start", "end", "party"]], left_on="date", right_on="start", by="state")
    m.loc[m.date >= m.end, "party"] = None
    return m.set_index("_i").party.reindex(range(len(state))).set_axis(state.index)


# ---------- Senate ----------
def senate_members() -> pd.DataFrame:
    v = pd.read_csv(io.BytesIO(_cached("HSall_members.csv", VOTEVIEW)))
    return v[(v.chamber == "Senate") & (v.congress >= 96)]


def senate_delegation() -> pd.DataFrame:
    s = senate_members()
    s = s.assign(p=s.party_code.map({100: "D", 200: "R"}).fillna("I"))
    c = s.groupby(["state_abbrev", "congress", "p"]).icpsr.nunique().unstack(fill_value=0)
    c = c.reindex(columns=["D", "R", "I"], fill_value=0).reset_index()
    c.columns = ["state", "congress", "sen_d", "sen_r", "sen_i"]
    c["start"] = c.congress.map(congress_start)
    return c


def _stewart() -> pd.DataFrame:
    x = pd.read_excel(io.BytesIO(_cached("senate_assignments_103-115-3.xls", STEWART_SENATE)))
    x = x[x["Committee Code"].isin(STEWART_CODES)]
    return pd.DataFrame({"state": x["State Name"].str.strip(), "congress": x.Congress,
                         "flag": x["Committee Code"].map(STEWART_CODES)})


def _snapshots() -> pd.DataFrame:
    v = senate_members()
    bio = v.dropna(subset=["bioguide_id"]).drop_duplicates("bioguide_id").set_index("bioguide_id").state_abbrev
    rows = []
    for congress, until in SNAPSHOTS.items():
        name = f"committee-membership-{congress}.yaml"
        p = RAW / name
        if not p.exists():
            c = requests.get(f"https://api.github.com/repos/{LEGISLATORS}/commits", timeout=60,
                             params={"path": "committee-membership-current.yaml", "until": until + "T00:00:00Z",
                                     "per_page": 1}).json()
            sha = c[0]["sha"]
            p.write_text(requests.get(f"https://raw.githubusercontent.com/{LEGISLATORS}/{sha}/"
                                      "committee-membership-current.yaml", timeout=60).text)
        y = yaml.safe_load(p.read_text())
        for tid, flag in THOMAS_IDS.items():
            for m in y.get(tid, []):
                rows.append({"state": bio.get(m["bioguide"]), "congress": congress, "flag": flag})
    return pd.DataFrame(rows)


def senate_committees() -> pd.DataFrame:
    a = pd.concat([_stewart(), _snapshots()], ignore_index=True).dropna(subset=["state"])
    f = a.assign(v=True).pivot_table(index=["state", "congress"], columns="flag", values="v", aggfunc="any")
    grid = pd.MultiIndex.from_product([sorted(STATE_ABBR.values()), range(103, 120)], names=["state", "congress"])
    f = f.reindex(grid).astype("boolean").fillna(False).astype(bool).reset_index()
    f.columns.name = None
    f = f.rename(columns={"approps": "sen_on_approps", "hsgac": "sen_on_hsgac", "epw": "sen_on_epw"})
    f["source"] = f.congress.map(lambda c: "congress-legislators" if c >= 116 else "stewart_woon")
    return f


def main() -> None:
    INTERIM.mkdir(parents=True, exist_ok=True)
    out = {"pres_margins": pres_margins(), "governors": governors(),
           "senate_delegation": senate_delegation(), "senate_committees": senate_committees()}
    for k, v in out.items():
        v.to_parquet(INTERIM / f"{k}.parquet", index=False)
        print(f"{k}: {len(v):,} rows")


if __name__ == "__main__":
    main()
