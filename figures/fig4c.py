"""Figure 4c. MCQ accuracy and 95% confidence interval widths by question attributes."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.transforms import blended_transform_factory

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / 'data' / '图4c_其他属性_绘图数据.csv'
WP, HP = 289, 283
MODELS = ['gpt', 'gemini', 'deepseek', 'qwen']
ML = {'gpt': 'GPT 6.1-sol', 'gemini': 'Gemini 3.8-Flash', 'deepseek': 'DeepSeek V4.1-Flash', 'qwen': 'Qwen 3.8-27B'}
BLUES = LinearSegmentedColormap.from_list('f_blue', ['#f6faff', '#ddeaf7', '#c5dbef', '#9dcae1', '#6caed6', '#4292c6', '#2272b6', '#08519c', '#08316d'])
REDS = LinearSegmentedColormap.from_list('f_red', ['#fff4ef', '#fedfd0', '#fcbaa0', '#fc9272', '#fb694a', '#ee3a2c', '#cb181d', '#a50f15', '#6b0310'])
GROUPS = [('Specificity', 'spec', [('single_paper_specific', 'Single-paper'), ('multi_source', 'Multi-source'),
                                   ('general_knowledge', 'General knowledge')]),
          ('Exposure', 'expo', [('body', 'Body text'), ('abstract', 'Abstract'), ('caption', 'Figure caption'), ('table', 'Table')]),
          ('Consequence', 'cons', [('background_knowledge', 'Background knowledge'),
                                            ('affects_experimental_operation', 'Experimental operation'),
                                            ('directly_affects_identification_conclusion', 'Identification conclusion')]),
          ('Publication year', 'year', [(t, t) for t in ('2005–2009', '2010–2014', '2015–2019', '2020–2025')])]
ROW_H, COL_W, TOP = 10.18, 22.25, 214  # points
X0 = (96, 195)
X_LABEL, X_N, X_HEAD = 74, 92, 3


def main():
    plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'font.size': 6.65,
                         'pdf.fonttype': 42, 'figure.dpi': 288, 'axes.linewidth': 0.55})
    rows = {(r['field'], r['level'], r['model']): r for r in csv.DictReader(open(DATA, encoding='utf-8')) if r['set'] == 'MCQ'}
    layout = []
    for gname, field, levels in GROUPS:
        layout.append(('head', gname, field, None))
        layout += [('row', nm, field, lv) for lv, nm in levels]
    nr = len(layout)
    acc, wid = np.full((nr, 4), np.nan), np.full((nr, 4), np.nan)
    for i, (kind, _, field, lv) in enumerate(layout):
        if kind == 'row':
            for j, m in enumerate(MODELS):
                r = rows[(field, lv, m)]
                acc[i, j] = 100 * float(r['est'])
                wid[i, j] = 100 * (float(r['hi']) - float(r['lo']))
    h = nr * ROW_H
    fig = plt.figure(figsize=(WP / 72, HP / 72))
    mats = [(acc, BLUES, Normalize(25, 90), 'Accuracy (%)', [30, 50, 70, 90]),
            (wid, REDS, Normalize(0, 20), '95% CI width (pp)', [0, 5, 10, 15, 20])]
    for k, (a, cmap, norm, title, ticks) in enumerate(mats):
        ax = fig.add_axes([X0[k] / WP, (TOP - h) / HP, 4 * COL_W / WP, h / HP])
        ax.pcolormesh(np.ma.masked_invalid(a), cmap=cmap, norm=norm, edgecolors='white', linewidth=0.55)
        ax.set_xlim(0, 4)
        ax.set_ylim(nr, 0)
        for i in range(nr):
            for j in range(4):
                if not np.isnan(a[i, j]):
                    ax.text(j + 0.5, i + 0.5, f'{a[i, j]:.1f}', ha='center', va='center', color=text_color(cmap(norm(a[i, j]))))
        ax.set_xticks(np.arange(4) + 0.5, [ML[m] for m in MODELS], rotation=90)
        ax.xaxis.tick_top()
        ax.set_yticks([])
        ax.tick_params(axis='x', direction='in', length=1.6, width=0.5, pad=2.3, labelsize=6.9)
        cax = fig.add_axes([X0[k] / WP, 20 / HP, 4 * COL_W / WP, 5 / HP])
        cb = fig.colorbar(ScalarMappable(norm, cmap), cax=cax, orientation='horizontal', ticks=ticks)
        cb.solids.set_rasterized(False)
        cb.outline.set_visible(False)
        for side in ('top', 'right', 'bottom', 'left'):
            cax.spines[side].set_visible(True)
            cax.spines[side].set_linewidth(0.5)
        cb.ax.tick_params(direction='in', length=1.45, width=0.5, pad=1.7, labelsize=6.65)
        cax.set_xlabel(title, labelpad=1.3, fontsize=7.25)
        if k == 0:
            tr = blended_transform_factory(ax.transAxes, ax.transData)
            w = 4 * COL_W
            ax.text((X_N - X0[0]) / w, 0.5, 'n', transform=tr, ha='right', va='center', fontstyle='italic', color='0.35')
            for i, (kind, label, field, lv) in enumerate(layout):
                if kind == 'head':
                    ax.text((X_HEAD - X0[0]) / w, i + 0.5, label, transform=tr, ha='left', va='center', fontweight='bold', fontsize=7.15)
                else:
                    nn = int(rows[(field, lv, 'gpt')]['n'])
                    ax.text((X_LABEL - X0[0]) / w, i + 0.5, label, transform=tr, ha='right', va='center')
                    ax.text((X_N - X0[0]) / w, i + 0.5, f'{nn:,}', transform=tr, ha='right', va='center', color='0.35')
    fig.text(3 / WP, 1 - 3 / HP, 'c', fontweight='bold', fontsize=10.826446, va='top', ha='left')
    check_overlap(fig)
    fig.savefig(DEST / 'fig4c.pdf', metadata={'CreationDate': None})
    plt.close(fig)


def text_color(rgba):
    '''White on dark cells, black on light ones: whichever has the higher WCAG contrast.'''
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgba[:3]]
    lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    return 'white' if lum < 0.179 else 'black'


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
