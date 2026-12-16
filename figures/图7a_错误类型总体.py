"""Reproduce the manuscript panel from figures/data. See source_data/index.csv for inputs."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

# Panel lettering is scaled for 10 pt at a manuscript width of 455.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / "data" / "图7a_错误类型总体_绘图数据.csv"
W, H = 150 / 25.4, 150 / 25.4 * 9 / 16
XLABEL = "Contradicted required facts (n)"
# y-axis labels use the same unified names as the legend (2026-12-08; were Entity / Numeric / Concept / Overgeneral / Direction / Other)
# unified error-type names (2026-12-08, same as Fig. 7b)
FULL = {"ENTITY": "Entity substitution", "NUMERIC": "Incorrect numerical value",
        "CONCEPT": "Incorrect concept", "OVERGENERAL": "Over-generalisation",
        "DIRECTION": "Reversed direction", "OTHER": "Other errors"}
# colour ramp of the exemplar, largest to smallest
RAMP = ["#d53e51", "#e77a7d", "#eb8487", "#f2afaa", "#e4bfc5", "#dbcddb", "#d4d8e9", "#8cb2ce"]


def main():
    plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "DejaVu Serif"], "font.size": 8,
                         "pdf.fonttype": 42, "axes.linewidth": 1.5})
    rows = sorted(csv.DictReader(open(DATA, encoding="utf-8")), key=lambda r: -int(r["n"]))
    keys = [r["etype"] for r in rows]
    val = np.array([int(r["n"]) for r in rows])
    n = len(val)
    share = val / val.sum()
    cmap = LinearSegmentedColormap.from_list("ramp", RAMP)
    colors = [cmap(i / (n - 1)) for i in range(n)]

    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0.265, 0.15, 0.385, 0.82])          # left margin widened for the longer unified names (2026-12-08)

    # --- ranked bars
    y = np.arange(n)[::-1]
    xmax = val.max() * 1.1
    ax.barh(y, val, height=0.6, color=colors, zorder=3)
    for yi, v in zip(y, val):
        ax.text(v + xmax * 0.012, yi, f"{v:,}", va="center", ha="left", fontsize=8, zorder=4)
        # Stop low-value guides before the inset, leaving its labels on white.
        guide_end = xmax if yi >= 3 else xmax * 0.24
        ax.plot([v + xmax * 0.085, guide_end], [yi, yi], ls=(0, (4, 3)), lw=0.5, color="#cfcfcf", zorder=1)
    ax.set_yticks(y, [FULL[k] for k in keys], fontweight="bold")
    ax.set_xlim(0, xmax)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xlabel(XLABEL, fontsize=9, fontweight="bold", labelpad=3)
    ax.tick_params(axis="x", width=1.5, length=3, labelsize=8)
    ax.tick_params(axis="y", length=0, pad=4)
    for lab in ax.get_xticklabels():
        lab.set_fontweight("bold")
    ax.spines[["top", "right"]].set_visible(False)

    # --- inset rose ring: angle and radius both follow the share, largest wedge pulled out
    # Position the inset and its labels in PDF points. Percentages still come
    # directly from the six counts, and the polar bar angles remain proportional.
    wp, hp = W * 72, H * 72
    cx, cy, scale = 214.0, 150.3, 38.5  # distance from left, from top, points per radial unit
    extent = 1.3 * scale
    ring = fig.add_axes([(cx - extent) / wp, 1 - (cy + extent) / hp,
                         2 * extent / wp, 2 * extent / hp], projection="polar")
    ring.set_theta_offset(np.pi / 2)
    ring.set_theta_direction(1)
    width = share * 2 * np.pi
    theta = np.cumsum(width) - width / 2
    r0 = 0.28
    outer = r0 + 0.2 + 0.52 * share / share.max()
    lift = np.where(np.arange(n) == 0, 0.035, 0.0)
    # Draw the smallest slice last, without a stroke. Its outer arc is less
    # than 0.9 pt, so an ordinary white outline would erase the entire fill.
    outlines = np.where(share < 0.01, 0.0, 0.85)
    ring.bar(theta, outer - r0, width=width, bottom=r0 + lift, color=colors,
             edgecolor="white", linewidth=outlines, zorder=3)
    ring.set_ylim(0, 1.3)
    ring.axis("off")

    # Keep the three closely spaced labels in their angular order. Each leader
    # begins just outside its slice and has its own bend and horizontal run.
    small = {"OTHER": (215.4, 105.0), "DIRECTION": (222.2, 114.0),
             "OVERGENERAL": (228.0, 123.0)}
    large = {"ENTITY": (175.0, 132.5, "right"),
             "NUMERIC": (216.0, 194.0, "center"),
             "CONCEPT": (251.0, 148.0, "left")}
    for k, t, radius, s in zip(keys, theta, outer + lift, share):
        if k in small:
            elbow, ty = small[k]
            x0 = cx - (scale * radius + 1.0) * np.sin(t)
            y0 = cy - (scale * radius + 1.0) * np.cos(t)
            fig.add_artist(plt.Line2D(np.array([x0, elbow, 242.0]) / wp,
                                      1 - np.array([y0, ty, ty]) / hp,
                                      transform=fig.transFigure, color="#65676a",
                                      lw=0.6, solid_capstyle="round", zorder=4))
            tx, align = 244.5, "left"
        else:
            tx, ty, align = large[k]
        fig.text(tx / wp, 1 - ty / hp, f"{s:.1%}", fontsize=8,
                 fontweight="bold", va="center", ha=align, zorder=5)

    # --- legend column: gradient strip + one entry per type (swatch, short name, full name)
    strip = fig.add_axes([0.675, 0.15, 0.018, 0.78])
    strip.imshow(np.linspace(0, 1, 256)[:, None], aspect="auto", cmap=cmap, origin="upper")
    strip.axis("off")
    lg = fig.add_axes([0.702, 0.15, 0.293, 0.78])
    lg.set_xlim(0, 1)
    lg.set_ylim(0, 1)
    lg.axis("off")
    lg.text(0.02, 1.015, "Most frequent", fontsize=8, fontweight="bold", va="bottom")
    lg.text(0.02, -0.015, "Least frequent", fontsize=8, fontweight="bold", va="top")
    step = 1 / n
    for i, k in enumerate(keys):
        top = 1 - i * step
        lg.add_patch(Rectangle((0.02, top - 0.065), 0.13, 0.065, color=colors[i], lw=0))
        lg.text(0.19, top - 0.0325, FULL[k], fontsize=8, va="center")

    fig.canvas.draw()  # settle tick and axis labels before measuring their extents
    check_overlap(fig)
    fig.text(0.01, 0.985, "a", fontweight="bold", fontsize=9.344986, va="top", ha="left")
    fig.savefig(DEST / "图7a_错误类型总体.pdf")
    fig.savefig(DEST / "图7a_错误类型总体.png", dpi=300)


def check_overlap(fig):
    """Print any pair of overlapping text boxes and any text leaving the canvas."""
    r = fig.canvas.get_renderer()
    texts = [t for t in fig.findobj(plt.Text) if t.get_text() and t.get_visible()]
    boxes = [(t.get_text(), t.get_window_extent(r)) for t in texts]
    W0, H0 = fig.bbox.width, fig.bbox.height
    for i, (a, ba) in enumerate(boxes):
        if ba.x0 < 0 or ba.y0 < 0 or ba.x1 > W0 or ba.y1 > H0:
            print("off canvas:", a)
        for b, bb in boxes[i + 1:]:
            if ba.overlaps(bb):
                print("overlap:", a, "|", b)


if __name__ == "__main__":
    main()
