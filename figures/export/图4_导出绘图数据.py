import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/exports"
OUT.mkdir(parents=True,exist_ok=True)
MODELS = ['gpt', 'gemini', 'deepseek', 'qwen']
B, CH = 2000, 500
rng = np.random.default_rng(20261125)
YEARS = ['2005–2009', '2010–2014', '2015–2019', '2020–2025']
MCQ_LEVELS = [('ktype', ['method', 'numeric', 'conclusion']),
              ('spec', ['single_paper_specific', 'multi_source', 'general_knowledge']),
              ('expo', ['body', 'abstract', 'caption', 'table']),
              ('cons', ['background_knowledge', 'affects_experimental_operation', 'directly_affects_identification_conclusion']),
              ('year', YEARS)]
HEADER = ['panel', 'set', 'field', 'level', 'model', 'n', 'est', 'lo', 'hi']


def boot(sums, cnts):
    '''Mean of sum / count over units with a percentile bootstrap CI (unit = question, or source article).'''
    s, c = np.asarray(sums, float), np.asarray(cnts, float)
    res = []
    for _ in range(B // CH):
        idx = rng.integers(0, len(s), size=(CH, len(s)))
        res.append(s[idx].sum(1) / c[idx].sum(1))
    res = np.concatenate(res)
    return s.sum() / c.sum(), float(np.quantile(res, 0.025)), float(np.quantile(res, 0.975))


def by_unit(vals, units):
    d = defaultdict(list)
    for v, u in zip(vals, units):
        d[u].append(v)
    return [sum(x) for x in d.values()], [len(x) for x in d.values()]


def wilson(k, n, z=1.959964):
    p = k / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return p, mid - h, mid + h


def write(name, header, rows):
    with open(OUT / name, 'w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(name, len(rows), 'rows')


def main():
    # MCQ: per-question mean over the three passes
    acc, attr = defaultdict(lambda: [0.0, 0]), {}
    for r in csv.DictReader(open(ROOT / 'analysis/inputs' / 'objective_long.csv', encoding='utf-8')):
        a = acc[(r['qid'], r['model'])]
        a[0] += float(r['correct'] in ('1', '1.0', 'True', 'true'))
        a[1] += 1
        attr[r['qid']] = r
    assert len(attr) == 7410 and all(v[1] == 3 for v in acc.values())
    qm = {k: v[0] / v[1] for k, v in acc.items()}

    def mcq(panel, field, levels):
        rows = []
        for lv in levels:
            qs = [q for q in attr if attr[q][field] == lv]
            for m in MODELS:
                e, lo, hi = boot([qm[(q, m)] for q in qs], [1] * len(qs))
                rows.append([panel, 'MCQ', field, lv, m, len(qs), round(e, 4), round(lo, 4), round(hi, 4)])
        assert sum(r[5] for r in rows) == 7410 * len(MODELS), field
        return rows

    # open-ended: per-question final-answer FCR (mean of 3 passes), cluster = source article
    kt = {r['item_id']: r['ktype_merged'] for r in csv.DictReader(open(ROOT / 'data/metadata/subjective_ktype_merged.csv', encoding='utf-8-sig'))}
    ev = {}
    for line in open(ROOT / 'data/questions' / 'g400.jsonl', encoding='utf-8'):
        r = json.loads(line)
        ev[r['presentation_id']] = r['evidence_structure']
    oe = [r for r in csv.DictReader(open(ROOT / 'analysis/inputs' / 'oe_items.csv', encoding='utf-8')) if r['model'] in MODELS]

    def ktype_of(pid):
        for k in (pid, pid[2:] if pid.startswith('G-') else pid):
            if k in kt:
                return kt[k]
        raise KeyError(pid)

    def oe_row(panel, st, field, lv, m, g):
        s, c = by_unit([float(r['fcr']) for r in g], [r['article'] for r in g])
        e, lo, hi = boot(s, c)
        return [panel, st, field, lv, m, len(g), round(e, 4), round(lo, 4), round(hi, 4)]

    # 4a: knowledge type
    rows = mcq('a', 'ktype', MCQ_LEVELS[0][1])
    for st, levels in (('G400', ['definition', 'method', 'conclusion', 'numeric']), ('GK100', ['definition', 'method', 'conclusion'])):
        for lv in levels:
            for m in MODELS:
                g = [r for r in oe if r['model'] == m and r['set'] == st and ktype_of(r['pid']) == lv]
                rows.append(oe_row('a', st, 'ktype', lv, m, g))
    write('图4a_知识类型_绘图数据.csv', HEADER, rows)

    # 4b: evidence structure of G400 questions
    rows = []
    for lv in ('single_passage', 'multi_passage_same_paper'):
        for m in MODELS:
            g = [r for r in oe if r['model'] == m and r['set'] == 'G400' and ev[r['pid']] == lv]
            rows.append(oe_row('b', 'G400', 'evidence', lv, m, g))
    write('图4b_证据结构_绘图数据.csv', HEADER, rows)

    # 4c: other attributes (MCQ)
    rows = []
    for field, levels in MCQ_LEVELS[1:]:
        rows += mcq('c', field, levels)
    write('图4c_其他属性_绘图数据.csv', HEADER, rows)

    # 4d: all 12 answers right / all 12 wrong
    ybin = {r['qid']: r['year_bin'] for r in csv.DictReader(open(ROOT / 'data/questions' / 'mcq.csv', encoding='utf-8-sig'))}
    right = {}
    for r in csv.DictReader(open(ROOT / 'analysis/inputs' / 'obj_items.csv', encoding='utf-8')):
        right[r['qid']] = (sum(int(float(r[f'{m}_r{i}'])) for m in MODELS for i in (1, 2, 3)), r['ktype'])
    assert set(right) == set(ybin) and len(right) == 7410
    groups = ([('all', 'all', lambda q: True)]
              + [('ktype', k, (lambda q, k=k: right[q][1] == k)) for k in ('method', 'numeric', 'conclusion')]
              + [('year', y, (lambda q, y=y: ybin[q] == y)) for y in YEARS])
    rows = []
    for grp, lv, sel in groups:
        qs = [q for q in right if sel(q)]
        nw = sum(right[q][0] == 0 for q in qs)
        nr = sum(right[q][0] == 12 for q in qs)
        pw, wl, wh = wilson(nw, len(qs))
        pr, rl, rh = wilson(nr, len(qs))
        rows.append([grp, lv, len(qs), nw, round(pw, 4), round(wl, 4), round(wh, 4), nr, round(pr, 4), round(rl, 4), round(rh, 4)])
    write('图4d_全对全错_绘图数据.csv', ['group', 'level', 'n', 'n_all_wrong', 'all_wrong', 'wrong_lo', 'wrong_hi', 'n_all_right', 'all_right', 'right_lo', 'right_hi'], rows)


if __name__ == '__main__':
    main()
