"""Reproduce the manuscript panel from figures/data. See source_data/index.csv for inputs."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch

# Panel lettering is scaled for 10 pt at a manuscript width of 455.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / "data" / "图7b_错误类型_按事实与模型_绘图数据.csv"
W, H = 150 / 25.4, 150 / 25.4 * 9 / 16

TYPES = ["ENTITY", "NUMERIC", "CONCEPT", "OVERGENERAL", "DIRECTION", "OTHER"]                # bottom to top
LABELS = ["Entity substitution", "Incorrect numerical value", "Incorrect concept",
          "Over-generalisation", "Reversed direction", "Other errors"]          # unified names (2026-12-08, same as Fig. 7a)
COLORS = ["#4f8ef7", "#f9f0b0", "#a8e6cf", "#8fbc9a", "#f58a8a", "#c6c3f5"]                 # exemplar palette, in order
BARS = [("fact", "yes", "Numerical\nfact"), ("fact", "no", "Non-numerical\nfact"),
        ("model", "gpt", "GPT 6.1-sol"), ("model", "gemini", "Gemini\n3.8-Flash"),
        ("model", "deepseek", "DeepSeek\nV4.1-Flash"), ("model", "qwen", "Qwen\n3.8-27B")]
GROUPS = {"fact": "By fact type", "model": "By model"}
BW, GAP, MINV = 0.5, 1.1, 0.5                       # bar width, gap between blocks (percentage points), smallest block drawn
YMAX = 152


def load():
    share, n = defaultdict(dict), {}
    for r in csv.DictReader(open(DATA, encoding="utf-8")):
        key = (r["scope"], r["level"])
        share[key][r["etype"]] = float(r["share_pct"])
        n[key] = int(r["n_total"])
    return share, n


def main():
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
                         "pdf.fonttype": 42})
    share, n = load()
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(left=0.085, right=0.985, top=0.975, bottom=0.215)

    def block(x, y, h, **kw):
        ax.add_patch(FancyBboxPatch((x - BW / 2 + 0.05, y), BW - 0.1, h, boxstyle="round,pad=0,rounding_size=0.05",
                                    mutation_aspect=YMAX / 6.3, **kw))

    xs, centres = [], defaultdict(list)
    for k, (scope, level, _) in enumerate(BARS):
        x = k + (0.9 if scope == "model" else 0.0)
        xs.append(x)
        centres[scope].append(x)
        y = 0.0
        for t, c in zip(TYPES, COLORS):
            v = share[(scope, level)][t]
            if v >= MINV:
                h = max(v - GAP, 0.35)
                block(x + 0.03, y - 0.5, h, fc="#000000", ec="none", alpha=0.07, zorder=1)        # shadow
                block(x, y, h, fc=c, ec="none", zorder=2)
            y += v
        ax.text(x, 101.5, f"n = {n[(scope, level)]:,}", ha="center", va="bottom", fontweight="bold", fontsize=8)

    ax.set_xticks(xs, [b[2] for b in BARS])
    ax.set_xlim(-0.8, xs[-1] + 0.8)
    ax.set_ylim(0, YMAX)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("Share of contradicted facts (%)", fontweight="bold", fontsize=8)
    ax.tick_params(length=0, labelsize=8)
    for scope, c in centres.items():
        ax.text(sum(c) / len(c), -27, GROUPS[scope], ha="center", va="top", fontweight="bold", fontsize=9)
    for sp in ax.spines.values():                    # dashed grey frame instead of solid axes
        sp.set_linestyle((0, (4, 3)))
        sp.set_color("#9a9a9a")
        sp.set_linewidth(0.8)

    ax.text(0.015, 0.975, "Error type", transform=ax.transAxes, va="top", fontweight="bold", fontsize=9)
    ax.text(0.13, 0.972, "(G400 initial responses; n = contradicted required facts)", transform=ax.transAxes,
            va="top", fontsize=8)
    handles = [Patch(fc=c, label=l) for l, c in zip(LABELS, COLORS)]
    ax.legend(handles=handles, ncol=3, loc="upper left", bbox_to_anchor=(0.005, 0.915), frameon=False, fontsize=8,
              handlelength=1.8, columnspacing=1.4, labelspacing=0.35)

    fig.text(0.01, 0.985, "b", fontweight="bold", fontsize=9.344986, va="top", ha="left")
    fig.savefig(DEST / "图7b_错误类型_按事实与模型.pdf")
    fig.savefig(DEST / "图7b_错误类型_按事实与模型.png", dpi=300)


if __name__ == "__main__":
    main()
