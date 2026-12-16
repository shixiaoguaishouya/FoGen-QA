"""Figure 6a. Rebuild the print layout from the supplied response data."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch
from matplotlib.transforms import blended_transform_factory

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / "data" / "图6a_首答行为构成_绘图数据.csv"
W, H = 520 / 72, 191 / 72

MODELS = ["gpt", "gemini", "deepseek", "qwen"]
ML = {"gpt": "GPT 6.1-sol", "gemini": "Gemini 3.8-Flash", "deepseek": "DeepSeek V4.1-Flash", "qwen": "Qwen 3.8-27B"}
CONDS = ["GK100", "self", "dep"]
CL = {"GK100": "GK100", "self": "Self-\ncont.", "dep": "Source-\ndep."}
KEYS = ["fully_correct", "partially_correct", "incorrect", "refusal"]                      # bottom to top
LABELS = ["Fully correct", "Partially correct", "Incorrect", "Refusal"]
DARK = ["#7f9fcb", "#fdd163", "#f4665b", "#b4b4b4"]
PALE = ["#c3d2e6", "#fdebb9", "#fbb7b0", "#e1e1e1"]
STEP, BW = 3.45, 0.62                                                                       # group pitch, bar width


def load():
    rows = {(r["condition"], r["model"]): r for r in csv.DictReader(open(DATA, encoding="utf-8"))}
    return np.array([[[float(rows[(c, m)][f"pct_{k}"]) for c in CONDS] for m in MODELS] for k in KEYS])  # k x m x c


def main():
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
                         "pdf.fonttype": 42, "axes.linewidth": 0.85})
    pct = load()
    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(left=0.065, right=0.989, top=0.885, bottom=0.212)
    top = np.cumsum(pct, axis=0)
    bot = top - pct
    xs = []
    for g, m in enumerate(MODELS):
        x = g * STEP + np.arange(len(CONDS))
        xs += list(x)
        for k in range(len(KEYS)):
            ax.bar(x, pct[k, g], BW, bottom=bot[k, g], color=DARK[k], ec="white", lw=0.6, zorder=3)
            for a in range(len(CONDS) - 1):
                ax.fill_between([x[a] + BW / 2, x[a + 1] - BW / 2], [bot[k, g, a], bot[k, g, a + 1]],
                                [top[k, g, a], top[k, g, a + 1]], color=PALE[k], lw=0, zorder=2)
            for xi, b, p in zip(x, bot[k, g], pct[k, g]):
                if p >= 7:
                    ax.text(xi, b + p / 2, f"{p:.0f}%", ha="center", va="center", fontsize=8,
                            fontweight="bold", fontstyle="italic", zorder=4)
    ax.set_xlim(-BW / 2 - 0.05, xs[-1] + BW / 2 + 0.05)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_xticks(xs, [CL[c] for _ in MODELS for c in CONDS], fontsize=8, linespacing=0.95)
    ax.set_ylabel("Initial responses (%)")
    ax.tick_params(direction="out", width=0.75, length=2.5, pad=2.25)
    tr = blended_transform_factory(ax.transData, ax.transAxes)
    for g, m in enumerate(MODELS):
        ax.text(g * STEP + 1, -0.192, ML[m], transform=tr, ha="center", va="top", fontweight="bold")
    ax.legend(handles=[Patch(fc=c, label=l) for c, l in zip(DARK[::-1], LABELS[::-1])], loc="lower center",
              bbox_to_anchor=(0.5, 1.0), ncol=4, frameon=False, fontsize=8, handlelength=1.1, columnspacing=1.6)
    fig.text(3 / (72 * W), 1 - 3 / (72 * H), "a", fontweight="bold", fontsize=10.743802, va="top", ha="left")
    fig.savefig(DEST / "fig6a.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
