"""FoGen-QA, Fig. 1b. Co-occurrence of marker, platform and application labels."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize

# Panel lettering is scaled for 10 pt at a manuscript width of 484.0 pt.
OUT = Path(__file__).resolve().parent
DEST = OUT.parent / 'work' / 'figures'
if __name__ == '__main__':
    DEST.mkdir(parents=True, exist_ok=True)
NODES = OUT / 'data' / '图1bc_覆盖面共现网络_节点.csv'
EDGES = OUT / 'data' / '图1bc_覆盖面共现网络_连线.csv'
W, H = 257 / 72, 288 / 72
NODE_CMAP = LinearSegmentedColormap.from_list('g', ['#b9e2b0', '#3fa55a', '#00441b'])
EDGE_CMAP = LinearSegmentedColormap.from_list('p', ['#d9d0ec', '#9b84cc', '#4b1d91'])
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
EDGE_MIN, GAP = 1.0, 2                              # % of all articles; empty slots between groups
TIERS = [(15, 1.5), (5, 1.0), (2, 0.75), (0, 0.5)]  # edge share (%) -> line width (pt)
R, LABEL_R = 77, 84  # points
S_MIN, S_MAX = (R*1.6/39)**2, (R*5.2/39)**2


def radial_text(ax, a, r, s, **kw):
    deg = np.degrees(a)
    right = np.cos(a) >= -1e-9
    ax.text(r * np.cos(a), r * np.sin(a), s, rotation=deg if right else deg + 180, rotation_mode='anchor',
            ha='left' if right else 'right', va='center', **kw)


def main():
    plt.rcParams.update({'savefig.bbox': None, 'pdf.use14corefonts': False, 'font.family': 'serif', 'font.serif': ['Times New Roman', 'DejaVu Serif'], 'font.size': 6.65,
                         'pdf.fonttype': 42, 'axes.linewidth': 0.75})
    nodes = list(csv.DictReader(open(NODES, encoding='utf-8')))
    edges = list(csv.DictReader(open(EDGES, encoding='utf-8')))
    order = list(dict.fromkeys((r['dimension'], r['label']) for r in nodes))
    total = sum(int(r['n_articles']) for r in {r['period']: r for r in nodes}.values())
    cnt, pair = defaultdict(int), defaultdict(int)
    for r in nodes:
        cnt[r['label']] += int(r['n'])
    for e in edges:
        pair[tuple(sorted((e['label_a'], e['label_b'])))] += int(e['n'])
    share = {l: 100 * c / total for l, c in cnt.items()}
    es = sorted((100 * c / total, key) for key, c in pair.items() if 100 * c / total >= EDGE_MIN)
    slots, gaps, k = {}, [], 0
    for dim in GROUP:
        gaps.append((dim, k + (GAP - 1) / 2)); k += GAP
        for d, l in order:
            if d == dim:
                slots[l] = k; k += 1
    ang = lambda s: np.pi / 2 - 2 * np.pi * (s + 0.5) / k
    nnorm, enorm = Normalize(0, max(share.values())), Normalize(0, es[-1][0])
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-131,126)
    ax.set_ylim(-156,132)
    ax.axis("off")
    for v, (la, lb) in es:
        a, b = ang(slots[la]), ang(slots[lb])
        lw = next(w for t, w in TIERS if v >= t)
        ax.plot([R * np.cos(a), R * np.cos(b)], [R * np.sin(a), R * np.sin(b)], color=EDGE_CMAP(enorm(v)), lw=lw*0.77,
                alpha=0.55 + 0.45 * enorm(v), solid_capstyle='round', zorder=1 + v)
    for d, l in order:
        a = ang(slots[l])
        ax.scatter(R * np.cos(a), R * np.sin(a), s=S_MIN + (S_MAX - S_MIN) * nnorm(share[l]),
                   color=NODE_CMAP(nnorm(share[l])), lw=0, zorder=200)
        radial_text(ax, a, LABEL_R, SHORT[l])
    for dim, s in gaps:
        radial_text(ax, ang(s), LABEL_R, GROUP[dim], fontweight='bold', fontsize=8, color='black')
    fig.text(3/(W*72), 1-3/(H*72), 'b', fontweight='bold', fontsize=10.743802, va='top', ha='left')
    bars = ((NODE_CMAP, nnorm, 'Articles with the label (%)'), (EDGE_CMAP, enorm, 'Articles with both labels (%)'))
    for m, (cmap, norm, title) in enumerate(bars):
        cax = fig.add_axes([(17+128*m)/257, 14/288, 94/257, 5/288])
        cb = fig.colorbar(ScalarMappable(norm, cmap), cax=cax, orientation='horizontal')
        cb.solids.set_rasterized(False)
        cb.outline.set_visible(False)
        cb.ax.tick_params(length=2, labelsize=7, pad=1, direction='in')
        cb.set_ticks([0, 20, 40] if m == 0 else [0, 10, 20, 30])
        cax.set_title(title, fontsize=7.5, pad=3)
    fig.savefig(DEST / 'Fig1b.pdf', metadata={'CreationDate': None})
    plt.close(fig)


if __name__ == '__main__':
    main()
