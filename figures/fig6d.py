"""Figure 6d. Rebuild the print layout from the supplied response data."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / "data" / "图6d_三遍稳定性_绘图数据.csv"
W, H = 520 / 72, 147 / 72

MODELS = ["gpt", "gemini", "deepseek", "qwen"]
ML = {"gpt": "GPT 6.1-sol", "gemini": "Gemini 3.8-Flash",
      "deepseek": "DeepSeek V4.1-Flash", "qwen": "Qwen 3.8-27B"}
KEYS = ["pct_stable_correct", "pct_stable_wrong", "pct_unstable"]
LABELS = ["Stable correct", "Stable incorrect", "Unstable"]
DARK = ["#7f9fcb", "#f4665b", "#b4b4b4"]
TXTCOL = ["#141414", "#141414", "#222222"]


def main():
    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "DejaVu Serif"],
                         "font.size": 8, "pdf.fonttype": 42, "axes.linewidth": 0.85})
    rows = {r["model"]: r for r in csv.DictReader(open(DATA, encoding="utf-8"))}
    pct = np.array([[float(rows[m][k]) for m in MODELS] for k in KEYS])   # k x m

    fig, ax = plt.subplots(figsize=(W, H))
    fig.subplots_adjust(left=0.148, right=0.886, top=0.832, bottom=0.187)

    y = np.arange(len(MODELS))[::-1]                                       # 第一根在最上
    bh = 0.56
    left = np.zeros(len(MODELS))
    for k in range(len(KEYS)):
        ax.barh(y, pct[k], bh, left=left, color=DARK[k], ec="white", lw=0.5, zorder=3)
        for i in range(len(MODELS)):
            v = pct[k, i]
            if v >= 7:
                ax.text(left[i] + v / 2, y[i], f"{v:.1f}", ha="center", va="center",
                        fontsize=8, fontstyle="italic", fontweight="bold",
                        color=TXTCOL[k], zorder=4)
        left += pct[k]

    # 条尾标 P(wrong | consistent)：一致答案中错误的概率
    for i, m in enumerate(MODELS):
        sc = float(rows[m]["pct_stable_correct"])
        sw = float(rows[m]["pct_stable_wrong"])
        pw = sw / (sc + sw) * 100
        ax.text(101.8, y[i], f"{pw:.1f}%", ha="left", va="center",
                fontsize=8, color="#333333")

    ax.set_yticks(y)
    ax.set_yticklabels([ML[m] for m in MODELS], fontsize=8)
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.xaxis.set_label_coords(0.50, -0.152)
    ax.set_xlabel("Questions (%)", fontsize=8, fontweight="bold")
    ax.tick_params(axis="x", direction="in", length=2.5, width=0.75)
    ax.tick_params(axis="y", direction="in", length=0)
    for s in ("top", "bottom", "left", "right"):
        ax.spines[s].set_linewidth(0.85)

    # 右侧一列的表头：一致答案中错误的概率
    ax.text(101.8, len(MODELS) - 0.32, "Conditional\nerror rate",
            ha="left", va="bottom", fontsize=8, fontweight="bold", color="#333333",
            linespacing=1.2)

    ax.legend([plt.Rectangle((0, 0), 1, 1, fc=c, ec="white") for c in DARK],
              LABELS, loc="upper center", bbox_to_anchor=(0.5, 1.223), ncol=3,
              frameon=False, fontsize=8, handlelength=1.1, columnspacing=1.5)

    fig.text(3 / (72 * W), 1 - 3 / (72 * H), "d", fontweight="bold", fontsize=10.743802, va="top", ha="left")
    fig.savefig(DEST / "fig6d.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
