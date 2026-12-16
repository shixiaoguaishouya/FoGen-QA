"""Reproduce the manuscript panel from figures/data. See source_data/index.csv for inputs."""
import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch, Polygon, Rectangle

# Panel lettering is scaled for 10 pt at a manuscript width of 460.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
STEM = "图5_混合效应模型_选择题与事实层"
DATA = OUT / "data" / f"{STEM}_绘图数据.csv"
LRT = OUT / "data" / f"{STEM}_似然比检验.csv"
W = H = 150 / 25.4

CLASSES = [("content", "Content", "#77ad78", "#bbd6bb"),
           ("exposure", "Exposure", "#c98986", "#e4c4c2"),
           ("model", "Model", "#7494ea", "#b9c9f4")]
GROUPS = [  # (key, title, class, levels in order; first level is the reference)
    ("numeric", "Numerical value required", "content", ["No", "Yes"]),
    ("ktype", "Knowledge type", "content", ["Method", "Conclusion", "Definition", "Numerical"]),
    ("spec", "Specificity", "content", ["Single-paper", "Multi-source", "General knowledge"]),
    ("cons", "Consequence", "content",
     ["Background knowledge", "Experimental operation", "Identification conclusion"]),
    ("expo", "Exposure", "exposure", ["Body text", "Abstract", "Figure caption", "Table", "Several places"]),
    ("year", "Publication year", "exposure", ["2005–2009", "2010–2014", "2015–2019", "2020–2025"]),
    ("model", "Model", "model", ["GPT 6.1-sol", "Gemini 3.8-Flash", "DeepSeek V4.1-Flash", "Qwen 3.8-27B"]),
]
SHORT = {}  # 标签已经足够简短，不需要缩写
# rows that are empty on purpose; every other (panel, group, level) must be in the data, see check_rows()
EMPTY = {("a", "numeric", "No"), ("a", "numeric", "Yes"), ("a", "ktype", "Definition"),
         ("a", "expo", "Several places")}
SKIP = {("b", "expo", "Figure caption"), ("b", "expo", "Table")}      # too few facts; see docstring
PANELS = [("a", "Multiple-choice questions (n = 88,920)"), ("b", "G400 required facts (n = 9,936)")]
XLIM = (0.05, 20)
TICKS = [0.1, 0.2, 0.5, 1, 2, 5, 10]
GROUP_GAP = 0.35                                                     # extra space above each group title (rows)


def layout():
    """y position (rows, top = 0) for every group title and level."""
    y, title_y, level_y = 0.0, {}, {}
    for k, (key, _, _, levels) in enumerate(GROUPS):
        if k:
            y += GROUP_GAP
        title_y[key] = y
        y += 1
        for lv in levels:
            level_y[(key, lv)] = y
            y += 1
    return title_y, level_y, y


def p_text(chi2, df, p):
    p = float(p)
    # two significant digits with the trailing zero kept (0.040, 0.30), so every test reads the same way
    ps = "P < 0.001" if p < 0.001 else f"P = {p:.{1 - math.floor(math.log10(p))}f}"
    return f"χ²({df}) = {float(chi2):.1f}, {ps}"


def density(ax, x0, se, y, half, color):
    t = np.linspace(-3.6, 3.6, 241)
    d = np.exp(-t ** 2 / 2)
    xs = 10 ** (np.log10(x0) + t * se)
    ax.fill_between(xs, y - half * d, y + half * d, color=color, lw=0, zorder=2)


def main():
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
                         "pdf.fonttype": 42, "axes.linewidth": 0.75})
    rename = {"GPT-6.1-sol": "GPT 6.1-sol", "Gemini 3.8 Flash": "Gemini 3.8-Flash",
              "DeepSeek-V4.1-Flash": "DeepSeek V4.1-Flash", "Qwen3.8-27B": "Qwen 3.8-27B"}
    est = {(r["panel"], r["group"], rename.get(r["level"], r["level"])): r
           for r in csv.DictReader(open(DATA, encoding="utf-8"))}
    check_rows(est)
    lrt = {(r["panel"], r["group"]): r for r in csv.DictReader(open(LRT, encoding="utf-8"))}
    cls = {c: (dark, pale) for c, _, dark, pale in CLASSES}
    title_y, level_y, n_rows = layout()

    fig = plt.figure(figsize=(W, H))
    L, PW, GAP, B, T = 0.285, 0.33, 0.04, 0.075, 0.86
    axes = [fig.add_axes([L + k * (PW + GAP), B, PW, T - B]) for k in range(2)]
    for k, ((panel, title), ax) in enumerate(zip(PANELS, axes)):
        ax.set_xscale("log")
        ax.set_xlim(*XLIM)
        ax.set_ylim(n_rows - 0.4, -0.6)
        ax.axvline(1, color="#434343", lw=0.75, ls=(0, (3, 3)), zorder=1)
        for key, gtitle, c, levels in GROUPS:
            dark, pale = cls[c]
            t = lrt.get((panel, key))
            if t:
                ax.text(0.975, title_y[key], p_text(t["chi2"], t["df"], t["p"]), transform=ax.get_yaxis_transform(),
                        ha="right", va="center", color="#666666", fontsize=8, zorder=6,
                        bbox=dict(fc="white", ec="none", pad=0.6))
            for i, lv in enumerate(levels):
                y = level_y[(key, lv)]
                r = est.get((panel, key, lv))
                if r is None or (panel, key, lv) in SKIP:
                    continue
                if r["is_reference"] == "1":
                    ax.scatter(1, y, s=14, facecolor="white", edgecolor="black", lw=0.75, zorder=5)
                    continue
                o, se = float(r["OR"]), float(r["se_log10"])
                half = float(np.clip(0.17 * se ** -0.35, 0.28, 0.46))
                density(ax, o, se, y, half, pale)
                ax.hlines(y, float(r["lo95"]), float(r["hi95"]), color="black", lw=0.75, zorder=3)
                lo50, hi50 = float(r["lo50"]), float(r["hi50"])
                ax.add_patch(Rectangle((lo50, y - 0.075), hi50 - lo50, 0.15, fc="black", lw=0, zorder=4))
                ax.scatter(o, y, s=14, color="black", lw=0, zorder=5)
        ax.set_xticks(TICKS, [f"{v:g}" for v in TICKS])
        ax.minorticks_off()
        ax.set_yticks([level_y[(g[0], lv)] for g in GROUPS for lv in g[3]])
        ax.set_yticklabels([])
        ax.tick_params(axis="both", direction="out", length=2.5, width=0.75, labelsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xlabel("Odds ratio (log scale)", fontsize=8)
        fig.text(L + k * (PW + GAP), T + 0.012, panel, fontweight="bold", fontsize=9.243410, va="bottom")
        fig.text(L + k * (PW + GAP) + 0.022, T + 0.012, title, fontsize=8, va="bottom")

    # row labels and group titles in the left column (shared by both panels)
    lab = fig.add_axes([0.005, B, L - 0.012, T - B])
    lab.set_xlim(0, 1)
    lab.set_ylim(n_rows - 0.4, -0.6)
    lab.axis("off")
    for key, gtitle, c, levels in GROUPS:
        lab.text(0.0, title_y[key], gtitle, ha="left", va="center", fontweight="bold", fontsize=8)
        for i, lv in enumerate(levels):
            lab.text(1.0, level_y[(key, lv)], SHORT.get(lv, lv) + ("  (ref.)" if i == 0 else ""),
                     ha="right", va="center", fontsize=8)

    # legend in the empty top-left of panel a (panel a has no "numerical value required" rows), as in the exemplar
    axes[0].legend(handles=[Patch(fc=d, label=l) for _, l, d, _ in CLASSES], loc="upper left",
                   bbox_to_anchor=(0.0, 1.015), frameon=False, fontsize=8, handlelength=1.4, handleheight=1.0,
                   labelspacing=0.25, borderaxespad=0.2)

    # gradient arrow across both panels: more likely correct to the right
    ar = fig.add_axes([L, 0.905, 2 * PW + GAP, 0.035])
    ar.set_xlim(0, 1)
    ar.set_ylim(-1, 1)
    ar.axis("off")
    n = 120
    for i in range(n):
        g = 0.93 * (1 - i / (n - 1))
        ar.add_patch(Rectangle((0.03 + 0.915 * i / n, -0.22), 0.915 / n + 0.001, 0.44, fc=(g, g, g), lw=0))
    ar.add_patch(Polygon([(0.945, -0.75), (0.945, 0.75), (1.0, 0.0)], closed=True, fc="black", lw=0))
    fig.text(L + PW + GAP / 2, 0.955, "Higher odds of a correct answer", ha="center", va="bottom", fontsize=9)

    check_overlap(fig)
    fig.savefig(DEST / f"{STEM}.pdf")
    fig.savefig(DEST / f"{STEM}.png", dpi=300)


def check_rows(est):
    """Stop if the row labels and the data disagree (a renamed level would otherwise just lose its point)."""
    rows = {(p, key, lv) for p, _ in PANELS for key, _, _, levels in GROUPS for lv in levels}
    missing = sorted(rows - set(est) - EMPTY)
    unused = sorted(set(est) - rows)
    stale = sorted(EMPTY & set(est))
    if missing or unused or stale:
        raise SystemExit(f"rows without data: {missing}\ndata without a row: {unused}\n"
                         f"listed as empty but present in the data: {stale}")


def check_overlap(fig):
    """Print overlapping text boxes and text leaving the canvas (drafting aid; prints nothing when clean)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    boxes = [(t.get_text(), t.get_window_extent(r)) for t in fig.findobj(plt.Text) if t.get_text() and t.get_visible()]
    for i, (a, ba) in enumerate(boxes):
        if ba.x0 < 0 or ba.y0 < 0 or ba.x1 > fig.bbox.width or ba.y1 > fig.bbox.height:
            print("off canvas:", a)
        for b, bb in boxes[i + 1:]:
            if ba.overlaps(bb):
                print("overlap:", a, "|", b)


if __name__ == "__main__":
    main()
