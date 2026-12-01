"""Project figures. Run `python -m dap.viz.figures` to rebuild all of them."""

import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter

from dap.ingest import thresholds as th
from dap.viz import theme


def fig_threshold_real() -> list:
    """Statewide PA per-capita indicator, nominal vs constant 2025 dollars, FY1986 onward."""
    tw = th.threshold_wide()["statewide"].dropna()
    cpi = th.load_cpi()
    # Notices index to CPI for the 12 months ending August; the calendar year before the FY is close enough.
    real = tw * cpi[th.BASE_YEAR] / tw.index.to_series().sub(1).map(cpi)

    theme.apply()
    fig, ax = plt.subplots(figsize=(8, 4.6))
    blue, orange = theme.SERIES[0], theme.SERIES[1]
    ax.plot(real.index, real.values, color=blue, label="In 2025 dollars")
    ax.plot(tw.index, tw.values, color=orange, label="Nominal (as published)")
    for s, c in [(real, blue), (tw, orange)]:
        ax.plot(s.index[-1], s.iloc[-1], "o", ms=6, color=c, mec=theme.SURFACE, mew=2)
    ax.annotate(f"${real.iloc[0]:.2f}", (real.index[0], real.iloc[0]), xytext=(6, 0),
                textcoords="offset points", color=theme.TEXT, fontsize=9)
    ax.annotate(f"${real[2000]:.2f}", (2000, real[2000]), xytext=(0, -16),
                textcoords="offset points", ha="center", color=theme.TEXT, fontsize=9)
    ax.annotate(f"${tw.iloc[-1]:.2f}", (tw.index[-1], tw.iloc[-1]), xytext=(6, 2),
                textcoords="offset points", color=theme.TEXT, fontsize=9)
    ax.annotate(f"${real.iloc[-1]:.2f}", (real.index[-1], real.iloc[-1]), xytext=(6, -11),
                textcoords="offset points", color=theme.TEXT, fontsize=9)
    ax.axvspan(1985.5, 2000.5, color=theme.GRID, alpha=0.5, lw=0, zorder=0)
    ax.text(1990.5, 0.25, "Flat $1.00,\nnot indexed", ha="center", color=theme.TEXT_2, fontsize=9)
    ax.axvline(1996, color=theme.NEUTRAL, lw=1, ls=(0, (3, 3)))
    ax.text(1996.3, 0.25, "Main analysis\nwindow starts", color=theme.TEXT_2, fontsize=8.5)
    ax.set_ylim(0, 3.4)
    ax.set_xlim(1985, 2029)
    ax.yaxis.set_major_formatter(StrMethodFormatter("${x:.2f}"))
    ax.set_xlabel("Federal fiscal year")
    ax.legend(loc="upper right", ncols=2)
    theme.title(ax, "FEMA's damage bar lost a third of its real value by 2000, then held steady",
                "Statewide Public Assistance per-capita impact indicator, $ of damage per resident")
    theme.source(fig, "Source: FEMA notices in the Federal Register (44 CFR 206.48); "
                      "BLS CPI-U. Real values use the calendar year before each FY.")
    fig.subplots_adjust(bottom=0.16)
    return theme.save(fig, "ref_pc_threshold_real")


ALL = [fig_threshold_real]

if __name__ == "__main__":
    for f in ALL:
        for p in f():
            print(p)
