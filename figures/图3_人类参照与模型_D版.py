"""Reproduce the manuscript panel from figures/data. See source_data/index.csv for inputs."""
import csv
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

# Panel lettering is scaled for 10 pt at a manuscript width of 438.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / "data" / "图3_人类与模型_绘图数据_v2.csv"
W, H = 15 / 2.54, 10.5 / 2.54
XMAX = 1.15

M = ["gpt", "gemini", "deepseek", "qwen"]
ML = {"gpt": "GPT 6.1-sol", "gemini": "Gemini 3.8-Flash",
      "deepseek": "DeepSeek V4.1-Flash", "qwen": "Qwen 3.8-27B"}
MC = {"gpt": "#1D79B2", "gemini": "#CC695F", "deepseek": "#349F48", "qwen": "#E9AB85"}
MK = {"gpt": "o", "gemini": "s", "deepseek": "D", "qwen": "^"}
HC = "#9D4036"
LABELS = ["Human"] + [ML[x] for x in M]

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
    rows = list(csv.DictReader(open(DATA, encoding="utf-8-sig")))
    h = {r["set"]: float(r["est"]) for r in rows if r["panel"] == "h"}
    m = {(r["set"], r["grp"]): (float(r["est"]), float(r["est_best"])) for r in rows if r["panel"] == "m"}
    return h, m


def finish(ax, ys, xlabel, title, letter, show_ylab):
    ax.axhline(ys[0] - 0.5, color="0.85", lw=0.5)
    for y in ys:
        ax.axhline(y, color="0.94", lw=0.4, zorder=0)
    ax.set_yticks(ys)
    if show_ylab:
        ax.set_yticklabels(LABELS)
    else:
        ax.set_yticklabels([])
        ax.tick_params(axis="y", left=False)
    ax.set_xlim(0, XMAX)
    ax.set_ylim(ys[-1] - 0.5, ys[0] + 0.9)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xlabel(xlabel, labelpad=3)
    ax.set_title(title, pad=14, loc="left")
    ax.text(0.99, 1.04, letter, transform=ax.transAxes, fontweight="bold",
            fontsize=9.707691, ha="right", va="bottom")
    for sp in ax.spines.values():
        sp.set_linewidth(0.75)
        sp.set_color("k")


def note(ax, x, y, s, color="k"):
    ax.annotate(s, (x, y), textcoords="offset points", xytext=(0, 7),
                ha="center", fontsize=8, color=color)


def points(ax, h, m, qset, title, letter, show_ylab):
    ys = np.arange(len(LABELS))[::-1]
    ax.scatter(h[qset], ys[0], marker="X", s=48, color=HC, lw=0, zorder=3)
    note(ax, h[qset], ys[0], f"{h[qset]:.2f}", HC)
    for y, mod in zip(ys[1:], M):
        est, _ = m[(qset, mod)]
        ax.scatter(est, y, marker=MK[mod], s=28, color=MC[mod], edgecolor="k", lw=0.5, zorder=3)
        note(ax, est, y, f"{est:.2f}")
    finish(ax, ys, "Fact coverage rate (FCR)", title, letter, show_ylab)


def dumbbell(ax, h, m, title, letter):
    ys = np.arange(len(LABELS))[::-1]
    hs, hd = h["self"], h["dep"]
    # Separate the near-coincident human endpoints only in the categorical direction.
    # The upper symbol is filled (self-contained), the lower one open (source-dependent).
    yc = ys[0] - 0.05  # reserve space below the two-line key for the difference above the pair
    yy = [yc - 0.125, yc + 0.125]
    ax.plot([hd, hs], yy, color=HC, lw=0.82, zorder=2)
    ax.scatter([hd, hs], yy, marker="X", s=38, facecolors=["white", HC],
               edgecolors=[HC, HC], linewidths=[0.72, 0.35], zorder=3)
    ax.annotate(f"+{hs - hd:.2f}", ((hs + hd) / 2, yc), textcoords="offset points",
                xytext=(0, 10.85), ha="center", va="baseline", fontsize=8, color=HC)
    for y, mod in zip(ys[1:], M):
        ds, dd = m[("self", mod)][0], m[("dep", mod)][0]
        ax.plot([dd, ds], [y] * 2, color=MC[mod], lw=1.5, zorder=2)
        ax.scatter(dd, y, marker=MK[mod], s=26, facecolor="none", edgecolor=MC[mod], lw=0.9, zorder=3)
        ax.scatter(ds, y, marker=MK[mod], s=26, color=MC[mod], edgecolor="k", lw=0.5, zorder=3)
        note(ax, (ds + dd) / 2, y, f"+{ds - dd:.2f}", "0.25")
    finish(ax, ys, "FCR by subgroup", title, letter, False)


def main():
    h, m = load()
    fig, axes = plt.subplots(1, 3, figsize=(W, H),
                             gridspec_kw=dict(wspace=0.16, left=0.225, right=0.99,
                                              bottom=0.12, top=0.83))
    points(axes[0], h, m, "GK100", "GK100", "a", True)
    points(axes[1], h, m, "G400", "G400", "b", False)
    dumbbell(axes[2], h, m, "G400 subgroups", "c")

    hh = [Line2D([], [], marker="X", ls="", color=HC, ms=8, label="Human mean")]
    hh += [Line2D([], [], marker=MK[x], ls="", color=MC[x], mec="k", mew=0.5, ms=6, label=ML[x]) for x in M]
    fig.legend(handles=hh, loc="upper center", ncol=5, bbox_to_anchor=(0.5, 0.995),
               handletextpad=0.3, columnspacing=0.9, fontsize=8.5)

    def key(ax, a, b):
        ax.legend(handles=[Line2D([], [], marker="o", ls="", mfc="0.3", mec="k", mew=0.5, ms=5, label=a),
                           Line2D([], [], marker="o", ls="", mfc="none", mec="0.3", mew=0.9, ms=5, label=b)],
                  loc="upper left", fontsize=8.02,
                  handletextpad=0.2, borderaxespad=0.3, borderpad=0, labelspacing=0.3)

    key(axes[2], "Self-contained", "Source-dependent")

    # Reproduce the saved Tavotto layout directly on the figure before export.
    # Positions are fractions of the canvas, measured from its top left.
    letter_positions = [[0.23120673602395692, 0.14574816829943785], [0.5056947641782408, 0.14574816829943785], [0.7675425967396154, 0.14697409732556227]]
    title_positions = [[0.3182936239007965, 0.1379655335441468], [0.587916996488369, 0.13796553354414678], [0.805112789439006, 0.13920681785300942]]
    for i, ax in enumerate(axes):
        for t in ax.texts[:5]:
            t.set_fontsize(8.02)
        for line in ax.lines[-5:]:
            line.set_linewidth(0.501)
        x, y = letter_positions[i]
        tag = ax.texts[5]
        tag.set_transform(fig.transFigure)
        tag.set_position((x, 1-y))
        x, y = title_positions[i]
        ax._autotitlepos = False
        ax._left_title.set_transform(fig.transFigure)
        ax._left_title.set_position((x, 1-y))
    for artist in axes[2].collections[1::2]:
        artist.set_linewidth(1.002)
    key_legend = axes[2].get_legend()
    for t in key_legend.get_texts():
        t.set_fontsize(8.02)
    key_legend.set_bbox_to_anchor((0, 0, 1, 1), transform=fig.transFigure)
    # Preserve the original key position without a padded, invisible border.
    pad = 0.4 * 8.02
    key_legend.set_loc((0.7482 + pad / (W*72), 1-0.2476 + pad / (H*72)))

    for ext in ("png", "pdf"):
        fig.savefig(DEST / f"图3_人类参照与模型_D版.{ext}", dpi=600)
    print("saved 图3_人类参照与模型_D版.png / .pdf")


if __name__ == "__main__":
    main()
