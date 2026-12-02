"""Chart 4 (P16): federal Public Assistance relative to NOAA-recorded damage, by state.

For each state, over approved major disasters requested 1999–2026 (the P15 PPML sample: PA declared and
observed, NOAA-covered hazards, COVID excluded):
- pa_per_dollar: total federal PA ÷ total NOAA damage for the same declarations (both 2025 $). Because both
  are summed over the same events, this equals PA per capita ÷ NOAA damage per capita.
- pa_per_resident: total federal PA ÷ mean state population 1999–2026.
- median_decl_ratio: the median of the per-declaration PA ÷ NOAA ratio (declarations with NOAA damage > 0), a
  view that is not dominated by the costliest events.

Outputs: reports/figures/chart4_aid_map.{png,svg} (static, matplotlib + geopandas) and
reports/figures/chart4_aid_map.html (interactive, plotly), plus reports/tables/p16_state_aid.csv.

Boundaries: Census cartographic boundary file (cb_2024_us_state_20m), cached in data/raw/census/.
Run with `python -m dap.viz.maps`.
"""

from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

import geopandas as gpd
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch
from shapely.affinity import scale, translate

from dap.build import requests as rq
from dap.ingest import population as popm
from dap.models import aid_ppml as pp
from dap.viz import theme

ROOT = Path(__file__).resolve().parents[3]
SHP_URL = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_20m.zip"
SHP_DIR = ROOT / "data" / "raw" / "census" / "cb_2024_us_state_20m"
TABLE = ROOT / "reports" / "tables" / "p16_state_aid.csv"

# Classes for PA per $ of NOAA damage (cents). Sequential blue ramp, steps 100/250/400/550/700.
BINS = [0, 0.15, 0.30, 0.60, 1.20, np.inf]
BIN_LABELS = ["under 15¢", "15–30¢", "30–60¢", "60¢–$1.20", "over $1.20"]
MPL_LABELS = [b.replace("$", "\\$") for b in BIN_LABELS]
RAMP = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
EQUAL_AREA = "ESRI:102003"   # USA Contiguous Albers Equal Area Conic


def boundaries() -> gpd.GeoDataFrame:
    if not any(SHP_DIR.glob("*.shp")):
        SHP_DIR.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(SHP_URL, headers={"User-Agent": "dap-research/0.1"})
        with urllib.request.urlopen(req, timeout=120) as r:
            zipfile.ZipFile(io.BytesIO(r.read())).extractall(SHP_DIR)
    g = gpd.read_file(next(SHP_DIR.glob("*.shp")))
    return g[g.STUSPS.isin(rq.STATES_DC)].rename(columns={"STUSPS": "state"})[["state", "NAME", "geometry"]]


def state_table(w: pd.DataFrame | None = None) -> pd.DataFrame:
    w = pp.sample() if w is None else w
    ps = pd.read_parquet(popm.OUT_STATE)
    mean_pop = ps[ps.year.between(1999, 2026)].groupby("state")["pop"].mean()
    w = w.assign(r=w.pa_fed_2025 / w.noaa_dmg_2025.where(w.noaa_dmg_2025 > 0))
    g = w.groupby("state").agg(declarations=("pa_fed_2025", "size"), pa_2025=("pa_fed_2025", "sum"),
                               noaa_2025=("noaa_dmg_2025", "sum"), median_decl_ratio=("r", "median"))
    top = w.sort_values("pa_fed_2025", ascending=False).groupby("state").head(1).set_index("state")
    g["largest_event"] = top.incident_name.str.title() + " (" + top.request_year.astype(str) + ")"
    g["largest_event_share"] = top.pa_fed_2025 / g.pa_2025
    g["pa_per_dollar"] = g.pa_2025 / g.noaa_2025
    g["mean_pop"] = mean_pop.reindex(g.index)
    g["pa_per_resident"] = g.pa_2025 / g.mean_pop
    g["noaa_per_resident"] = g.noaa_2025 / g.mean_pop
    g["cls"] = pd.cut(g.pa_per_dollar, BINS, labels=False, right=False)
    g.attrs["national"] = g.pa_2025.sum() / g.noaa_2025.sum()
    return g


def _place(geom, xmin: float, ymin: float, factor: float):
    g = scale(geom, factor, factor, origin="centroid")
    bx, by, _, _ = g.bounds
    return translate(g, xmin - bx, ymin - by)


def _shift_ak_hi(geo: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Project to equal-area Albers and move Alaska and Hawaii into insets below the south-west states."""
    geo = geo.to_crs(EQUAL_AREA).copy()
    for st, xmin, ymin, f in (("AK", -2.4e6, -1.65e6, 0.35), ("HI", -1.15e6, -1.55e6, 1.0)):
        m = geo.state == st
        geo.loc[m, "geometry"] = [_place(geo.loc[m, "geometry"].union_all(), xmin, ymin, f)]
    return geo


def static_map(t: pd.DataFrame, geo: gpd.GeoDataFrame) -> list[Path]:
    g = _shift_ak_hi(geo).merge(t.reset_index(), on="state", how="left")
    theme.apply()
    fig, ax = plt.subplots(figsize=(11, 7))
    cmap, norm = ListedColormap(RAMP), BoundaryNorm(range(len(RAMP) + 1), len(RAMP))
    g.plot(column="cls", cmap=cmap, norm=norm, ax=ax, edgecolor=theme.SURFACE, linewidth=0.8)
    if g.cls.isna().any():
        g[g.cls.isna()].plot(ax=ax, color="#efefef", edgecolor=theme.SURFACE, linewidth=0.8)
    halo = [pe.withStroke(linewidth=2.5, foreground=theme.SURFACE)]
    # Selective labels: the three highest and three lowest states, plus the largest by PA dollars.
    lab = set(t.pa_per_dollar.nlargest(3).index) | set(t.pa_per_dollar.nsmallest(3).index) | {"LA", "FL"}
    small = {"CT", "RI", "DE", "NJ", "MD", "MA", "NH", "VT", "DC"}
    offsets = {"CT": (3.2e5, -2.4e5), "RI": (3.0e5, -0.6e5), "NJ": (3.0e5, -1.4e5), "MA": (3.4e5, 0.5e5)}
    for _, r in g[g.state.isin(lab)].iterrows():
        x, y = r.geometry.representative_point().coords[0]
        txt = f"{r.state}\n{r.pa_per_dollar * 100:.0f}¢" if r.pa_per_dollar < 1 else f"{r.state}\n\\${r.pa_per_dollar:.2f}"
        if r.state in small:
            dx, dy = offsets.get(r.state, (3e5, 0))
            ax.annotate(txt, (x, y), (x + dx, y + dy), fontsize=8, color=theme.TEXT, va="center",
                        arrowprops={"arrowstyle": "-", "color": theme.TEXT_2, "lw": 0.6}, path_effects=halo)
        else:
            dark = r.cls is not None and r.cls >= 3
            ax.text(x, y, txt, ha="center", va="center", fontsize=8,
                    color=theme.SURFACE if dark else theme.TEXT,
                    path_effects=None if dark else halo)
    ax.set_axis_off()
    handles = [Patch(facecolor=c, edgecolor=theme.SURFACE, label=lbl) for c, lbl in zip(RAMP, MPL_LABELS, strict=True)]
    fig.legend(handles=handles, title="Federal PA per \\$1 of\nNOAA-recorded damage", loc="lower left",
               fontsize=9, title_fontsize=9, frameon=False, bbox_to_anchor=(0.83, 0.14), alignment="left")
    nat = t.attrs["national"]
    fig.suptitle(f"Federal rebuilding aid ranged from {t.pa_per_dollar.min() * 100:.0f}¢ to \\${t.pa_per_dollar.max():.2f} "
                 "per dollar of recorded storm damage",
                 x=0.03, ha="left", fontsize=13, fontweight="bold", y=0.97)
    fig.text(0.03, 0.915, "Federal Public Assistance obligated ÷ NOAA Storm Events damage for the same major disasters, "
             f"requested 1999–2026 (2025 \\$). National: {nat * 100:.0f}¢ per \\$1", fontsize=9.5, color=theme.TEXT_2)
    theme.source(fig, "High values often mean NOAA under-recorded a catastrophe (Sandy in NY: \\$25 M recorded vs "
                      "\\$20.8 bn of PA) rather than generous aid; low values often mean NOAA counted private and crop losses "
                      "PA does not cover.\nCOVID-19 declarations excluded. Sources: OpenFEMA PA Funded Projects, "
                      "NOAA Storm Events, Census. Interactive version: chart4_aid_map.html")
    fig.subplots_adjust(left=0.02, right=0.82, top=0.9, bottom=0.08)
    return theme.save(fig, "chart4_aid_map")


def interactive_map(t: pd.DataFrame) -> Path:
    import plotly.graph_objects as go

    d = t.reset_index()
    d = d.assign(cls=d.cls.fillna(-1).astype(int))
    colorscale = []
    for i, c in enumerate(RAMP):
        colorscale += [(i / len(RAMP), c), ((i + 1) / len(RAMP), c)]
    money = lambda v: f"${v / 1e9:,.1f} bn" if v >= 1e9 else f"${v / 1e6:,.0f} M"
    d["hover"] = [
        f"<b>{r.state}</b><br>PA per $1 of NOAA damage: <b>{r.pa_per_dollar * 100:,.0f}¢</b> "
        f"({BIN_LABELS[r.cls]})<br>Median per declaration: {r.median_decl_ratio * 100:,.0f}¢<br>"
        f"Federal PA: {money(r.pa_2025)} (${r.pa_per_resident:,.0f} per resident)<br>"
        f"NOAA damage: {money(r.noaa_2025)} (${r.noaa_per_resident:,.0f} per resident)<br>"
        f"Declarations: {r.declarations}<br>Largest: {r.largest_event}, {r.largest_event_share:.0%} of the state's PA"
        for r in d.itertuples()]
    fig = go.Figure(go.Choropleth(
        locations=d.state, locationmode="USA-states", z=d.cls + 0.5, zmin=0, zmax=len(RAMP),
        colorscale=colorscale, marker_line_color="white", marker_line_width=1,
        text=d.hover, hovertemplate="%{text}<extra></extra>",
        colorbar={"title": {"text": "Federal PA per $1<br>of NOAA damage", "font": {"size": 12}},
                  "tickvals": [i + 0.5 for i in range(len(RAMP))], "ticktext": BIN_LABELS,
                  "thickness": 14, "len": 0.6, "outlinewidth": 0}))
    nat = t.attrs["national"]
    fig.update_layout(
        title={"text": "Federal rebuilding aid per dollar of recorded storm damage, by state, 1999–2026"
                       f"<br><sup>Federal Public Assistance ÷ NOAA damage for the same major disasters (2025 $). "
                       f"National: {nat * 100:.0f}¢ per $1. Hover a state for details.</sup>",
               "x": 0.02, "font": {"size": 17, "color": theme.TEXT}},
        geo={"scope": "usa", "projection_type": "albers usa", "bgcolor": "white", "showlakes": False},
        font={"family": "sans-serif", "color": theme.TEXT}, margin={"l": 10, "r": 10, "t": 80, "b": 70},
        paper_bgcolor="white", hoverlabel={"bgcolor": "white", "font_size": 12},
        annotations=[{"text": "High values often mean NOAA under-recorded a catastrophe (e.g. Sandy in NY); low values "
                              "often mean NOAA counted private and crop losses that PA does not cover.<br>Sources: "
                              "OpenFEMA PA Funded Projects, NOAA Storm Events, Census. COVID-19 declarations excluded.",
                      "x": 0.01, "y": -0.08, "xref": "paper", "yref": "paper", "showarrow": False, "align": "left",
                      "font": {"size": 11, "color": theme.TEXT_2}}])
    out = theme.FIG_DIR / "chart4_aid_map.html"
    fig.write_html(out, include_plotlyjs="cdn", full_html=True)
    return out


def main() -> list[Path]:
    t = state_table()
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(TABLE)
    paths = static_map(t, boundaries()) + [interactive_map(t)]
    for p in paths:
        print(p)
    return paths


if __name__ == "__main__":
    main()
