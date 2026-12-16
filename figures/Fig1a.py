"""FoGen-QA, Fig. 1a. Question counts by year and knowledge type."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / "data" / "图1a_题库年份分布_绘图数据.csv"
W, H = 520 / 72, 168 / 72
TYPES = ["method", "numeric", "conclusion"]
LABELS = ["Method", "Numerical", "Conclusion"]
COLORS = ["#7f9fcb", "#fdd163", "#f4665b"]
BAND = "#f2f2f2"


def main():
    plt.rcParams.update({'savefig.bbox': None, 'pdf.use14corefonts': False, "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
                         "pdf.fonttype": 42, "axes.linewidth": 0.75, "xtick.direction": "in", "ytick.direction": "in",
                         "xtick.major.width": 0.75, "ytick.major.width": 0.75})
    rows = list(csv.DictReader(open(DATA, encoding="utf-8")))
    ys = np.array([int(r["year"]) for r in rows])
    assert sum(int(r["n_total"]) for r in rows) == 7410
    assert all(sum(int(r["n_" + k]) for k in TYPES) == int(r["n_total"]) for r in rows)
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(left=33/520, right=1-6/520, top=1-19/168, bottom=15/168)
    periods = list(dict.fromkeys(r["period"] for r in rows))
    for i, p in enumerate(periods):
        yr = [int(r["year"]) for r in rows if r["period"] == p]
        n = sum(int(r["n_total"]) for r in rows if r["period"] == p)
        if i % 2 == 0:
            ax.axvspan(min(yr) - 0.5, max(yr) + 0.5, color=BAND, lw=0, zorder=0)
        if i < len(periods) - 1:
            ax.axvline(max(yr) + 0.5, color="#999999", lw=0.5, ls="--", zorder=1)
        ax.text((min(yr) + max(yr)) / 2, 809, p, ha="center", va="center", fontsize=8)
        ax.text((min(yr) + max(yr)) / 2, 745, f"n = {n:,}", ha="center", va="center", fontsize=8)
    bottom = np.zeros(len(ys))
    for t, c in zip(TYPES, COLORS):
        v = np.array([int(r[f"n_{t}"]) for r in rows])
        ax.bar(ys, v, 0.72, bottom=bottom, color=c, lw=0, zorder=2)
        bottom += v
    ax.set_xlim(2004.5, 2025.5)
    ax.set_ylim(0, 860)
    ax.set_xticks([2005, 2010, 2015, 2020, 2025])
    ax.set_yticks([0, 200, 400, 600, 800])
    ax.set_ylabel("Number of questions", fontweight="bold")
    ax.tick_params(top=False, bottom=False, right=True, length=2.5, pad=2.5)
    fig.text(3/(W*72), 1-3/(H*72), 'a', fontweight='bold', fontsize=10.743802, va='top', ha='left')
    ax.legend(handles=[Patch(fc=c, label=l) for c, l in zip(COLORS, LABELS)], loc="lower center",
              bbox_to_anchor=(0.5, 1.01), ncol=3, frameon=False, handlelength=1.0, columnspacing=2.0, borderaxespad=0)
    fig.savefig(DEST / 'Fig1a.pdf', metadata={'CreationDate': None})
    plt.close(fig)


if __name__ == "__main__":
    main()
