"""Figure 6b. Rebuild the print layout from the supplied response data."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / "data" / "图6b_追问后结果_绘图数据.csv"
W, H = 220 / 72, 177 / 72

ML = {"gpt": "GPT 6.1-sol", "gemini": "Gemini 3.8-Flash", "deepseek": "DeepSeek V4.1-Flash", "qwen": "Qwen 3.8-27B"}
KEYS = ["fully_correct", "partially_correct", "incorrect", "refusal"]
LABELS = ["Fully correct", "Partially correct", "Incorrect", "Repeated refusal"]
COLORS = ["#29b6e6", "#94dbf2", "#f2a59d", "#b4b4b4"]
TITLE = "Follow-up after a refusal (G400)"


def main():
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 7.55,
                         "pdf.fonttype": 42, "axes.linewidth": 0.85})
    rows = sorted(csv.DictReader(open(DATA, encoding="utf-8")), key=lambda r: -int(r["n_followup"]))
    n = np.array([int(r["n_followup"]) for r in rows])
    parts = np.array([[int(r[f"n_{k}"]) for r in rows] for k in KEYS])
    fig, ax = plt.subplots(figsize=(W, H))
    L, R = 0.352, 0.96
    fig.subplots_adjust(left=L, right=R, top=0.72, bottom=0.157)
    y = np.arange(len(rows))[::-1]
    left = np.zeros(len(rows))
    for k, (lab, c) in enumerate(zip(LABELS, COLORS)):
        ax.barh(y, parts[k], left=left, height=0.62, color=c, label=lab)
        left += parts[k]
    xmax = n.max() * 1.2
    for yi, v in zip(y, n):
        ax.text(v + xmax * 0.012, yi, f"n = {v}", va="center", ha="left", fontsize=7.5)
    ax.set_yticks(y, [ML[r["model"]] for r in rows], fontweight="bold")
    ax.tick_params(left=False)
    ax.set_xlim(0, xmax)
    ax.set_xticks([0, 200, 400, 600])
    ax.tick_params(axis="x", length=2.5, width=0.75, pad=2)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("Follow-up responses (n)", fontweight="bold", fontsize=8)
    for s in ("left", "top", "right"):
        ax.spines[s].set_visible(False)
    for lab in ax.get_xticklabels():
        lab.set_fontweight("bold")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=7.5, handlelength=1.2,
              handleheight=1.0, borderaxespad=0.2, labelspacing=0.3, columnspacing=1.1)
    # title sits under a full-width rule, as in the exemplar
    fig.lines.append(plt.Line2D([L, R], [0.957, 0.957], transform=fig.transFigure, color="black", lw=1.0))
    fig.text((L + R) / 2, 0.938, TITLE, ha="center", va="top", fontweight="bold", fontsize=8)
    fig.text(3 / (72 * W), 1 - 3 / (72 * H), "b", fontweight="bold", fontsize=10.743802, va="top", ha="left")
    fig.savefig(DEST / "fig6b.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
