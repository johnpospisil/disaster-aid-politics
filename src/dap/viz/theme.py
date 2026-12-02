"""Shared chart theme (dataviz skill reference palette, light mode).

Categorical hues are assigned in fixed slot order and follow the entity, never its rank.
For scatter plots and maps, use at most the first three slots (the all-pairs CVD cap).
"""

import re
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

FIG_DIR = Path(__file__).resolve().parents[3] / "reports" / "figures"

SURFACE = "#ffffff"
TEXT = "#191919"
TEXT_2 = "#666666"
GRID = "#e6e6e6"
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
NEUTRAL = "#9c9c9c"

SOURCE_FS = 8


def apply() -> None:
    mpl.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "font.family": "sans-serif", "font.size": 10,
        "text.color": TEXT, "axes.labelcolor": TEXT_2, "xtick.color": TEXT_2, "ytick.color": TEXT_2,
        "axes.edgecolor": GRID, "axes.grid": True, "axes.grid.axis": "y",
        "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
        "axes.titlelocation": "left", "axes.titlesize": 13, "axes.titleweight": "bold",
        "lines.linewidth": 2, "legend.frameon": False, "ytick.major.size": 0, "ytick.minor.size": 0,
        "axes.unicode_minus": True,
        "axes.prop_cycle": mpl.cycler(color=SERIES),
    })


def minus(text: str) -> str:
    """Typographic minus for signed numbers in annotations ("-5.2" -> "−5.2"); leaves words and ranges alone."""
    return re.sub(r"(?<![\w.])-(?=\d)", "\u2212", text)


def title(ax, headline: str, subtitle: str | None = None) -> None:
    """Headline states the finding; subtitle says what is plotted and the units."""
    ax.set_title(headline, pad=26 if subtitle else 10)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, color=TEXT_2, fontsize=10, va="bottom")


def source(fig, text: str) -> None:
    fig.text(0.01, 0.01, text, color=TEXT_2, fontsize=SOURCE_FS, ha="left", va="bottom")


def save(fig, name: str) -> list[Path]:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    paths = [FIG_DIR / f"{name}.png", FIG_DIR / f"{name}.svg"]
    for p in paths:
        fig.savefig(p, dpi=200 if p.suffix == ".png" else None, bbox_inches="tight")
    plt.close(fig)
    return paths
