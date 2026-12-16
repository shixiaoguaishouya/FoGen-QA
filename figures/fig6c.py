"""Figure 6c. Rebuild the print layout from the supplied response data."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
A = OUT / "data" / "图6c_构成_绘图数据.csv"
W, H = 290 / 72, 177 / 72

CATS = ["FULLY_CORRECT", "PARTIALLY_CORRECT", "INCORRECT", "REFUSAL"]
LAB = {"FULLY_CORRECT": "Fully correct", "PARTIALLY_CORRECT": "Partially correct",
       "INCORRECT": "Incorrect", "REFUSAL": "Refusal"}
COL = {"FULLY_CORRECT": "#7f9fcb", "PARTIALLY_CORRECT": "#fdd163",
       "INCORRECT": "#f4665b", "REFUSAL": "#b4b4b4"}


def main():
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 7.5,
                         "pdf.fonttype": 42, "axes.linewidth": 0.75,
                         "xtick.direction": "in", "ytick.direction": "in"})
    a = list(csv.DictReader(open(A, encoding="utf-8")))
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0.174, 0.237, 0.676, 0.590])

    order = [("gpt", "original"), ("gpt", "relaxed"), ("qwen", "original"), ("qwen", "relaxed")]
    ys = {("gpt", "original"): 3.1, ("gpt", "relaxed"): 2.1,
          ("qwen", "original"): 0.7, ("qwen", "relaxed"): -0.3}
    for gen, prompt in order:
        rows = [r for r in a if r["gen"] == gen and r["prompt"] == prompt]
        y, left = ys[(gen, prompt)], 0.0
        for cat in CATS:
            s = float(next(x for x in rows if x["category"] == cat)["share"])
            ax.barh(y, s, left=left, height=0.62, color=COL[cat], edgecolor="white", linewidth=0.5)
            if s >= 6:
                ax.text(left + s / 2, y, f"{s:.0f}", ha="center", va="center", fontsize=7.5,
                        color="#141414", fontweight="bold")
            left += s
        ax.text(102, y, f"FCR {float(rows[0]['fcr']):.1f}%", ha="left", va="center", fontsize=7.5)
    ax.set_xlim(0, 100); ax.set_ylim(-0.95, 3.75)
    ax.set_yticks([ys[k] for k in order])
    ax.set_yticklabels(["GPT 6.1-sol\noriginal", "GPT 6.1-sol\nrelaxed", "Qwen 3.8-27B\noriginal", "Qwen 3.8-27B\nrelaxed"],
                       fontsize=7.5)
    ax.tick_params(axis="y", length=0, pad=3)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.tick_params(axis="x", length=2.5, pad=2)
    ax.set_xlabel("Final responses (%)", labelpad=3, fontsize=8, fontweight="bold")

    hs = [Patch(facecolor=COL[c], edgecolor="none", label=LAB[c]) for c in CATS]
    fig.legend(handles=hs, loc="upper center", bbox_to_anchor=(0.517, 0.973), ncol=4, frameon=False,
               fontsize=7.5, handlelength=1.2, columnspacing=1.0, handletextpad=0.5)
    fig.text(3 / (72 * W), 1 - 3 / (72 * H), "c", fontweight="bold", fontsize=10.743802, va="top", ha="left")
    # sample size note, below the x-axis title (moved there 2026-12-08 after it collided with the legend on top)
    fig.text(0.5, 0.021, "GPT 6.1-sol: 106 questions / 318 responses;   Qwen 3.8-27B: 62 questions / 186 responses",
             fontsize=7.1, ha="center", va="bottom", color="#333333")
    fig.savefig(DEST / "fig6c.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
