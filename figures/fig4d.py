"""Figure 4d. Shares of MCQs answered incorrectly or correctly in all twelve trials, based on raw counts."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / 'data' / '图4d_全对全错_绘图数据.csv'
WP, HP = 225, 283

WRONG, RIGHT = '#f4665b', '#7f9fcb'
NAMES = {'all': 'All questions', 'method': 'Method', 'numeric': 'Numerical', 'conclusion': 'Conclusion'}
GAPS = {1: 0.5, 4: 0.5}                      # extra space before row i: after 'all' and after the knowledge types


def main():
    plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'font.size': 7.5,
                         'pdf.fonttype': 42, 'figure.dpi': 288, 'axes.linewidth': 0.55})
    rows = list(csv.DictReader(open(DATA, encoding='utf-8')))
    fig, ax = plt.subplots(figsize=(WP / 72, HP / 72))
    fig.subplots_adjust(left=49 / WP, right=221 / WP, top=260 / HP, bottom=27 / HP)
    y, pos = 0.0, []
    for i, r in enumerate(rows):
        y += GAPS.get(i, 0.0)
        n = int(r['n'])
        wrong, right = 100 * int(r['n_all_wrong']) / n, 100 * int(r['n_all_right']) / n
        ax.barh(y, -wrong, 0.62, color=WRONG, zorder=3)
        ax.barh(y, right, 0.62, color=RIGHT, zorder=3)
        ax.text(-wrong - 0.6, y, f'{wrong:.1f}%', ha='right', va='center', fontsize=6.85)
        ax.text(right + 0.6, y, f'{right:.1f}%', ha='left', va='center', fontsize=6.85)
        pos.append((y, NAMES.get(r['level'], r['level'])))
        y += 1
    ax.axvline(0, color='0.35', lw=0.75, zorder=4)
    ax.set_yticks([p for p, _ in pos], [t for _, t in pos])
    ax.set_ylim(y - 0.4, -0.6)
    ax.set_xlim(-20, 40)
    ax.set_xticks([-10, 0, 10, 20, 30], ['10', '0', '10', '20', '30'])
    ax.set_xlabel('Share of questions (%)', labelpad=2.5)
    ax.tick_params(axis='x', direction='in', length=2.4, pad=2.2, width=0.5, labelsize=7)
    ax.tick_params(axis='y', direction='in', length=0, labelsize=7.25)
    fig.text(3 / WP, 1 - 3 / HP, 'd', fontweight='bold', fontsize=10.826446, va='top', ha='left')
    fig.legend(handles=[Patch(fc=WRONG, label='All 12 answers wrong'), Patch(fc=RIGHT, label='All 12 answers right')],
              loc='upper center', bbox_to_anchor=(0.545, 1 - 4 / HP), ncol=2, frameon=False, fontsize=7.25, handlelength=1.15, handletextpad=0.5, borderaxespad=0.02,
              columnspacing=2.0)
    fig.savefig(DEST / 'fig4d.pdf', metadata={'CreationDate': None})
    plt.close(fig)


if __name__ == '__main__':
    main()
