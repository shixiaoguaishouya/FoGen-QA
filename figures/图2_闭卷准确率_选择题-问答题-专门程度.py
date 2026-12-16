"""Reproduce the manuscript panel from figures/data. See source_data/index.csv for inputs."""
import csv
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

# Panel lettering is scaled for 10 pt at a manuscript width of 373.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / "data" / "图2_闭卷准确率_选择题-问答题-专门程度_绘图数据.csv"
W, H = 15 / 2.54, 11.25 / 2.54

M = ["gpt", "gemini", "deepseek", "qwen"]
ML = {"gpt": "GPT 6.1-sol", "gemini": "Gemini 3.8-Flash", "deepseek": "DeepSeek V4.1-Flash", "qwen": "Qwen 3.8-27B"}
MC = {"gpt": "#1D79B2", "gemini": "#CC695F", "deepseek": "#349F48", "qwen": "#E9AB85"}
MK = {"gpt": "o", "gemini": "s", "deepseek": "D", "qwen": "^"}
SETS = ["GK100", "G400", "self", "dep"]
SL = {"GK100": "GK100", "G400": "G400", "self": "Self-contained", "dep": "Source-dependent"}
SPEC = ["multi_source", "single_paper_specific"]

mpl.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 9,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "axes.labelweight": "bold",
    "axes.linewidth": 0.75, "xtick.major.width": 0.75, "ytick.major.width": 0.75,
    "xtick.direction": "in", "ytick.direction": "in",
    "xtick.minor.visible": False, "ytick.minor.visible": False,
    "legend.frameon": False, "pdf.fonttype": 42,
})


def load():
    rows = list(csv.DictReader(open(DATA, encoding="utf-8")))
    a = {r["model"]: r for r in rows if r["panel"] == "a"}
    b = {(r["set"], r["model"]): r for r in rows if r["panel"] == "b"}
    c = {(r["subgroup"], r["spec"], r["model"]): r for r in rows if r["panel"] == "c"}
    return a, b, c


def v(r, k):
    return float(r[k])


def letter(ax, s, dx):
    ax.text(dx, 1.02, s, transform=ax.transAxes, fontweight="bold", fontsize=11.399379, ha="right", va="bottom")


def panel_a(ax, a):
    for i, m in enumerate(M[::-1]):
        r = a[m]
        # Each row has a coloured estimate and its capped interval above
        # three grey run markers. Only the vertical display offsets differ.
        mid = i + 0.265
        lo, hi = v(r, "lo"), v(r, "hi")
        ax.plot([lo, hi], [mid, mid], color="0.18", lw=0.65, solid_capstyle="butt", zorder=2)
        ax.vlines([lo, hi], mid - 0.082, mid + 0.082, color="0.18", lw=0.65, zorder=2)
        ax.scatter(v(r, "est"), mid, marker=MK[m], color=MC[m],
                   s=5 if m != "deepseek" else 3.5, edgecolor="0.08", lw=0.32, zorder=4)
        ax.scatter([v(r, k) for k in ("run1", "run2", "run3")],
                   [i + 0.055, i - 0.105, i - 0.265], s=6.25,
                   facecolor="white", edgecolor="0.4", lw=0.65, zorder=3)
    ax.axvline(0.25, ls="--", color="0.5", lw=0.75)
    ax.text(0.26, 3.3, "chance", color="0.4")
    ax.set_yticks(range(4), [ML[m] for m in M[::-1]])
    ax.set_xlim(0.2, 0.8)
    ax.set_ylim(-0.6, 3.6)
    ax.set_xlabel("MCQ accuracy")


def panel_b(ax, b):
    off = np.array([0.27, 0.09, -0.09, -0.27])
    for i, s in enumerate(SETS[::-1]):
        for j, m in enumerate(M):
            r, y = b[(s, m)], i + off[j]
            ax.plot([v(r, "lo"), v(r, "hi")], [y, y], color=MC[m], lw=1.0)
            ax.scatter(v(r, "est"), y, marker=MK[m], color=MC[m], s=18, edgecolor="k", lw=0.5, zorder=3)
    for i in range(len(SETS) - 1):
        ax.axhline(i + 0.5, color="0.85", lw=0.5)
    ax.set_yticks(range(len(SETS)), [SL[s] for s in SETS[::-1]])
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.5, len(SETS) - 0.5)
    ax.set_xlabel("Fact coverage rate (FCR)")


def panel_c(ax, c, sg, first):
    for i, m in enumerate(M[::-1]):
        multi, single = (v(c[(sg, s, m)], "est") for s in SPEC)
        ax.plot([single, multi], [i, i], color=MC[m], lw=1.5, zorder=2)
        ax.scatter(multi, i, marker=MK[m], color=MC[m], s=28, edgecolor="k", lw=0.5, zorder=3)
        ax.scatter(single, i, marker=MK[m], facecolor="white", edgecolor=MC[m], s=28, lw=1.5, zorder=3)
        for x in (single, multi):
            ax.text(x, i + 0.22, f"{x:.2f}", ha="center", va="bottom")
    ax.set_xlim(0, 0.8)
    ax.set_ylim(-0.5, 3.75)
    ax.set_title(SL[sg])
    ax.set_xlabel("FCR")
    ax.set_yticks(range(4))
    ax.set_yticklabels([ML[m] for m in M[::-1]] if first else [])


def main():
    a, b, c = load()
    fig = plt.figure(figsize=(W, H))
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.25], height_ratios=[1, 0.9], hspace=0.55, wspace=0.55,
                          left=0.2, right=0.98, top=0.89, bottom=0.15)
    ax = fig.add_subplot(gs[0, 0])
    panel_a(ax, a)
    letter(ax, "a", -0.5)
    ax = fig.add_subplot(gs[0, 1])
    panel_b(ax, b)
    letter(ax, "b", -0.3)
    g2 = gs[1, :].subgridspec(1, 2, wspace=0.15)
    for k, sg in enumerate(["self", "dep"]):
        ax = fig.add_subplot(g2[0, k])
        panel_c(ax, c, sg, k == 0)
        if k == 0:
            letter(ax, "c", -0.5)

    h = [Line2D([], [], color=MC[m], marker=MK[m], mec="k", mew=0.5, ls="none", ms=5, label=ML[m]) for m in M]
    fig.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=4, handletextpad=0.3, columnspacing=1.2)
    h = [Line2D([], [], marker="o", color="0.3", ls="none", ms=5, label="Multi-source (filled)"),
         Line2D([], [], marker="o", mfc="white", mec="0.3", mew=1.5, ls="none", ms=5, label="Single-paper (hollow)")]
    fig.legend(handles=h, loc="lower center", bbox_to_anchor=(0.59, 0.0), ncol=2)
    fig.savefig(DEST / "图2_闭卷准确率_选择题-问答题-专门程度.pdf")
    fig.savefig(DEST / "图2_闭卷准确率_选择题-问答题-专门程度.png", dpi=300)


if __name__ == "__main__":
    main()
