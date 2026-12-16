"""Figure 4b. G400 fact coverage for single and multiple passages. Grey lines show 95% confidence intervals."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
DATA = OUT / 'data' / '图4b_证据结构_绘图数据.csv'
WP, HP = 225, 238

MODELS = ['gpt', 'gemini', 'deepseek', 'qwen']
ML = {'gpt': 'GPT 6.1-sol', 'gemini': 'Gemini 3.8-Flash', 'deepseek': 'DeepSeek V4.1-Flash', 'qwen': 'Qwen 3.8-27B'}
MC = {'gpt': '#1D79B2', 'gemini': '#CC695F', 'deepseek': '#349F48', 'qwen': '#E9AB85'}
MK = {'gpt': 'o', 'gemini': 's', 'deepseek': 'D', 'qwen': '^'}


def load():
    return {(r['level'], r['model']): (float(r['est']), float(r['lo']), float(r['hi']))
            for r in csv.DictReader(open(DATA, encoding='utf-8'))}


def main():
    plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'font.size': 7.5,
                         'pdf.fonttype': 42, 'figure.dpi': 288, 'axes.linewidth': 0.55})
    b = load()
    fig, ax = plt.subplots(figsize=(WP / 72, HP / 72))
    fig.subplots_adjust(left=74 / WP, right=217 / WP, top=211 / HP, bottom=27 / HP)
    for i, m in enumerate(MODELS):
        s, u = b[('single_passage', m)], b[('multi_passage_same_paper', m)]
        for t in (s, u):
            ax.hlines(i, t[1], t[2], color='0.6', lw=0.75, zorder=1)
        ax.plot([u[0], s[0]], [i, i], color=MC[m], lw=1.15, zorder=2)
        ax.scatter(s[0], i, marker=MK[m], color=MC[m], s=26, ec='black', lw=0.5, zorder=3)
        ax.scatter(u[0], i, marker=MK[m], fc='white', ec=MC[m], s=26, lw=1.0, zorder=3)
    ax.set_yticks(range(len(MODELS)), [ML[m] for m in MODELS])
    ax.set_ylim(len(MODELS) - 0.4, -0.6)
    ax.set_xlim(0.0, 0.6)
    ax.set_xticks([0.1, 0.2, 0.3, 0.4, 0.5, 0.6])
    ax.set_xlabel('G400 FCR', labelpad=2.5)
    ax.tick_params(axis='x', direction='in', length=2.4, pad=2.2, width=0.5, labelsize=7)
    ax.tick_params(axis='y', direction='in', length=0, labelsize=7.35)
    fig.text(3 / WP, 1 - 3 / HP, 'b', fontweight='bold', fontsize=10.826446, va='top', ha='left')
    fig.legend(handles=[Line2D([], [], marker='o', color='0.3', ls='none', ms=4.8, mec='black', mew=0.5, label='Single passage'),
                       Line2D([], [], marker='o', mfc='white', mec='0.3', mew=1.0, ls='none', ms=4.8, label='Multiple passages')],
              loc='upper center', bbox_to_anchor=(0.55, 1 - 3 / HP), ncol=2, frameon=False, fontsize=7.25, columnspacing=2, handlelength=1, handletextpad=0.5, borderaxespad=0.02)
    fig.savefig(DEST / 'fig4b.pdf', metadata={'CreationDate': None})
    plt.close(fig)


if __name__ == '__main__':
    main()
