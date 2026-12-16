"""Figure 4a. Model accuracy and fact coverage by knowledge type. Vertical lines show 95% confidence intervals."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / 'data' / '图4a_知识类型_绘图数据.csv'
WP, HP = 289, 238

MODELS = ['gpt', 'gemini', 'deepseek', 'qwen']
ML = {'gpt': 'GPT 6.1-sol', 'gemini': 'Gemini 3.8-Flash', 'deepseek': 'DeepSeek V4.1-Flash', 'qwen': 'Qwen 3.8-27B'}
MC = {'gpt': '#1D79B2', 'gemini': '#CC695F', 'deepseek': '#349F48', 'qwen': '#E9AB85'}
MK = {'gpt': 'o', 'gemini': 's', 'deepseek': 'D', 'qwen': '^'}
LEVELS = [('definition', 'Definition'), ('method', 'Method'), ('conclusion', 'Conclusion'), ('numeric', 'Numerical')]
ROWS = [('MCQ', 'Multiple-choice questions', 'Accuracy', (0.3, 0.85), [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]),
        ('G400', 'G400 open-ended questions', 'FCR', (0.0, 0.8), [0, 0.2, 0.4, 0.6, 0.8]),
        ('GK100', 'GK100 open-ended questions', 'FCR', (0.6, 1.04), [0.6, 0.7, 0.8, 0.9, 1.0])]
OFF = [-0.27, -0.09, 0.09, 0.27]                      # x offset of the four models inside a group
AX_L, AX_R, H, PITCH, TOP = 47 / WP, 283 / WP, 46 / HP, 69 / HP, 211 / HP
GREY = '#706c6c'


def main():
    plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'font.size': 7.25,
                         'pdf.fonttype': 42, 'figure.dpi': 288, 'axes.linewidth': 0.55})
    d = {(r['set'], r['level'], r['model']): r for r in csv.DictReader(open(DATA, encoding='utf-8'))}
    fig = plt.figure(figsize=(WP / 72, HP / 72))
    xr = AX_L - 15.5 / WP                                   # right edge of the grey wedge
    for k, (st, title, yl, ylim, yt) in enumerate(ROWS):
        top = TOP - k * PITCH
        ax = fig.add_axes([AX_L, top - H, AX_R - AX_L, H])
        have = [(i, lv, nm) for i, (lv, nm) in enumerate(LEVELS) if (st, lv, 'gpt') in d]
        for i, lv, _ in have:
            for o, m in zip(OFF, MODELS):
                r = d[(st, lv, m)]
                c = MC[m]
                ax.vlines(i + o, float(r['lo']), float(r['hi']), color=c, lw=0.72, zorder=2)
                ax.scatter(i + o, float(r['est']), marker=MK[m], s=15, fc=to_rgba(c, 0.45), ec=to_rgba(c, 0.95), lw=0.68, zorder=3)
        ax.set_xlim(-0.55, 3.55)
        ax.set_ylim(*ylim)
        ax.set_xticks([i for i, _, _ in have], [nm for _, _, nm in have])
        ax.set_yticks(yt, [f'{v:.1f}' for v in yt])
        ax.tick_params(direction='in', length=2.25, width=0.5, labelsize=6.7, pad=1.9)
        n = sum(int(d[(st, lv, 'gpt')]['n']) for _, lv, _ in have)
        fig.text((AX_L + AX_R) / 2, top + 2.4 / HP, f'{title} (n = {n:,})', ha='center', va='bottom')
        fig.text(7 / WP, top - H / 2, yl, rotation=90, ha='center', va='center')
        fig.add_artist(Polygon([(xr - 6 / WP, top), (xr, top), (xr, top - H)], closed=True, transform=fig.transFigure, fc=GREY, lw=0))
        fig.text(xr - 12 / WP, top - H / 2, 'Higher is better', rotation=90, ha='center', va='center', fontsize=6.7,
                 fontweight='bold', color=GREY)
    ax.set_xlabel('Knowledge type', labelpad=2)
    fig.text(3 / WP, 1 - 3 / HP, 'a', fontweight='bold', fontsize=10.826446, va='top', ha='left')
    fig.legend(handles=[Line2D([], [], ls='none', marker=MK[m], ms=4.3, mfc=to_rgba(MC[m], 0.45), mec=to_rgba(MC[m], 0.95), mew=0.7,
                               label=ML[m]) for m in MODELS],
               loc='upper center', bbox_to_anchor=(0.52, 1 - 3 / HP), ncol=4, frameon=False, fontsize=7.0, handletextpad=0.32, handlelength=0.95, borderaxespad=0.02,
               columnspacing=1.15)
    check_overlap(fig)
    fig.savefig(DEST / 'fig4a.pdf', metadata={'CreationDate': None})
    plt.close(fig)


def check_overlap(fig):
    '''Print overlapping text boxes and text leaving the canvas (drafting aid; prints nothing when clean).'''
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    boxes = [(t.get_text(), t.get_window_extent(r)) for t in fig.findobj(plt.Text) if t.get_text() and t.get_visible()]
    for i, (a, ba) in enumerate(boxes):
        if ba.x0 < 0 or ba.y0 < 0 or ba.x1 > fig.bbox.width or ba.y1 > fig.bbox.height:
            print('off canvas:', a)
        for b, bb in boxes[i + 1:]:
            if ba.overlaps(bb):
                print('overlap:', a, '|', b)


if __name__ == '__main__':
    main()
