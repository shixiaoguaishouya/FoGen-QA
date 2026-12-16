"""FoGen-QA, Fig. 1c. Changes in label prevalence between publication periods."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
NODES = OUT / 'data' / '图1bc_覆盖面共现网络_节点.csv'
W, H = 253 / 72, 288 / 72
C_OLD, C_NEW = '#4a93c7', '#f08a3c'
SHORT = {'autosomal_STR': 'Autosomal STR', 'SNP': 'SNP', 'Y_STR': 'Y-STR', 'mtDNA': 'mtDNA', 'X_STR': 'X-STR',
         'InDel': 'InDel', 'RNA': 'RNA', 'DNA_methylation': 'Methylation', 'microbiome': 'Microbiome',
         'microhaplotype': 'Microhaplotype', 'capillary_electrophoresis': 'CE', 'qPCR_digital_PCR': 'qPCR / dPCR',
         'MPS_NGS': 'MPS / NGS', 'microarray': 'Microarray', 'mass_spectrometry': 'Mass spec.', 'rapid_DNA': 'Rapid DNA',
         'population_genetics': 'Population genetics', 'individual_identification_database': 'ID / database',
         'extraction_quantification_sample_quality': 'Extraction / QC', 'kinship_parentage': 'Kinship',
         'statistics_evidence_interpretation': 'Statistics', 'mixture_interpretation': 'Mixture',
         'quality_assurance_proficiency': 'QA / proficiency', 'body_fluid_identification': 'Body fluid',
         'ancestry_inference': 'Ancestry', 'species_nonhuman_DNA': 'Non-human', 'DNA_transfer_trace': 'DNA transfer',
         'disaster_remains_identification': 'Disaster ID', 'appearance_prediction': 'Appearance',
         'age_estimation': 'Age', 'FIGG': 'FIGG'}
GROUP = {'marker': 'Marker', 'platform': 'Platform', 'application': 'Application'}


def main():
    plt.rcParams.update({'savefig.bbox': None, 'pdf.use14corefonts': False, 'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'font.size': 6.9,
                         'pdf.fonttype': 42, 'axes.linewidth': 0.75})
    nodes = list(csv.DictReader(open(NODES, encoding='utf-8')))
    order = list(dict.fromkeys((r['dimension'], r['label']) for r in nodes))
    p0, p1 = list(dict.fromkeys(r['period'] for r in nodes))
    share = {(r['period'], r['label']): float(r['share_pct']) for r in nodes}
    groups = []
    for dim in GROUP:
        labs = [l for d, l in order if d == dim]
        groups.append((dim, sorted(labs, key=lambda l: share[(p0, l)] - share[(p1, l)])))
    n_rows = sum(len(g[1]) + 1 for g in groups)
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([61/253, 24/288, 164/253, 246/288])
    ax.set_xlim(-1.5, 62); ax.set_ylim(n_rows - 0.4, -0.6)
    ticks, y = [], 0
    for dim, labs in groups:
        ax.annotate(GROUP[dim], xy=(0, y), xycoords=('axes fraction', 'data'), xytext=(-3, 0),
                    textcoords='offset points', ha='right', va='center', fontweight='bold', fontsize=7.6,
                    color='black')
        for l in labs:
            y += 1
            a, b = share[(p0, l)], share[(p1, l)]
            ax.axhline(y, color='0.9', lw=0.5, zorder=0)
            ax.plot([a, b], [y, y], color='0.6', lw=0.75, zorder=1)
            ax.scatter([a], [y], s=11, color=C_OLD, lw=0, zorder=3)
            ax.scatter([b], [y], s=11, color=C_NEW, lw=0, zorder=3)
            d = b - a
            txt = '0.0' if abs(d) < 0.05 else f'{d:+.1f}'.replace('-', '−')
            ax.text(1.035, y, txt, transform=ax.get_yaxis_transform(), ha='left', va='center',
                    fontweight='bold' if abs(d) >= 10 else 'normal')
            ticks.append((y, SHORT[l]))
        y += 1
    ax.set_yticks([t[0] for t in ticks]); ax.set_yticklabels([t[1] for t in ticks])
    ax.tick_params(axis='y', length=0, direction='in', pad=3)
    ax.set_xticks([0, 20, 40, 60])
    ax.tick_params(axis='x', direction='in', length=2.5, pad=2)
    ax.set_xlabel('Articles with the label (%)', labelpad=2, fontsize=7.5)
    ax.text(1.035, 1.018, 'Δ (pp)', transform=ax.transAxes, ha='left', va='bottom')
    hs = [Line2D([], [], marker='o', ls='', color=C_OLD, markersize=3.8, label=p0),
          Line2D([], [], marker='o', ls='', color=C_NEW, markersize=3.8, label=p1)]
    ax.legend(handles=hs, loc='lower right', bbox_to_anchor=(0.98, 1.005), ncol=2, frameon=False,
              handletextpad=0.2, columnspacing=1.4, fontsize=7.5, borderaxespad=0)
    fig.text(3/(W*72), 1-3/(H*72), 'c', fontweight='bold', fontsize=10.743802, va='top', ha='left')
    fig.savefig(DEST / 'Fig1c.pdf', metadata={'CreationDate': None})
    plt.close(fig)


if __name__ == '__main__':
    main()
