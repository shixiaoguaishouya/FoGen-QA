from pathlib import Path
import csv, re, sys

ROW = re.compile(r'^\s*(\S+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s+([\d.]+e[+-]\d+))?\s*$')
PONLY = re.compile(r'^\s*([\d.]+e[+-]\d+)\s*$')
LRT = re.compile(r'drop (\w+)\s+chi2 ([\d.]+) df (\d+) p ([\d.e+-]+)')

# group key, zh, en; then levels: (term or None for the reference), zh, en
GROUPS = [
    ('numeric', '要求数值', 'Numerical value required', [
        (None, '否', 'No'), ('numericnumeric', '是', 'Yes')]),
    ('ktype', '知识类型', 'Knowledge type', [
        (None, '方法', 'Method'), ('ktypeconclusion', '结论', 'Conclusion'),
        ('ktypedefinition', '定义', 'Definition'), ('ktypenumeric', '数值', 'Numerical')]),
    ('spec', '专门性', 'Specificity', [
        (None, '只在来源文章', 'Single-paper'), ('specmulti_source', '其他文章也报道', 'Multi-source'),
        ('specgeneral_knowledge', '通识', 'General knowledge')]),
    ('expo', '原文位置', 'Position in article', [
        (None, '正文', 'Body text'), ('expoabstract', '摘要', 'Abstract'), ('expocaption', '图注', 'Figure caption'),
        ('expotable', '表格', 'Table'), ('expomultiple', '多处', 'Several places')]),
    ('cons', '答错后果', 'Consequence of error', [
        (None, '背景知识', 'Background knowledge'), ('consaffects_experimental_operation', '影响实验操作', 'Experimental operation'),
        ('consdirectly_affects_identification_conclusion', '直接影响鉴定结论', 'Identification conclusion')]),
    ('year', '发表年份', 'Publication year', [
        (None, '2005–2009', '2005–2009'), ('year2010–2014', '2010–2014', '2010–2014'),
        ('year2015–2019', '2015–2019', '2015–2019'), ('year2020–2025', '2020–2025', '2020–2025')]),
    ('model', '模型', 'Model', [
        (None, 'GPT-6.1-sol', 'GPT-6.1-sol'), ('modelgemini', 'Gemini 3.8 Flash', 'Gemini 3.8 Flash'),
        ('modeldeepseek', 'DeepSeek-V4.1-Flash', 'DeepSeek-V4.1-Flash'), ('modelqwen', 'Qwen3.8-27B', 'Qwen3.8-27B')]),
]


def parse(lines):
    terms, pvals, lrt, sd = [], [], {}, ''
    for ln in lines:
        m = ROW.match(ln)
        if m and m.group(1) != '(Intercept)':
            terms.append([m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5)])
            continue
        m = PONLY.match(ln)
        if m:
            pvals.append(m.group(1))
            continue
        m = LRT.search(ln)
        if m:
            lrt[m.group(1)] = (m.group(2), m.group(3), m.group(4))
        if ln.startswith('random intercept SD'):
            sd = ln.split(':', 1)[1].strip()
    if pvals:  # facts file prints p in a separate block, intercept first
        pvals = pvals[1:]
        if len(pvals) != len(terms):
            raise SystemExit(f'p values {len(pvals)} != terms {len(terms)}')
        for t, p in zip(terms, pvals):
            t[4] = p
    return {t[0]: t for t in terms}, lrt, sd


def main():
    root = Path(__file__).resolve().parents[3]
    obj_txt = root / "analysis/reference/glmer_objective_v2_final_20261201.txt"
    fact_txt = root / "analysis/reference/facts_glmer.txt"
    out = root / "work/fig5_stage1"
    out.mkdir(parents=True,exist_ok=True)
    obj = parse(open(obj_txt, encoding='utf-8').read().splitlines())
    lines = open(fact_txt, encoding='utf-8').read().splitlines()
    a = next(i for i, l in enumerate(lines) if l.startswith('===== primary'))
    b = next(i for i, l in enumerate(lines) if l.startswith('===== robustness'))
    fact = parse(lines[a:b])
    known = {t for g in GROUPS for t, _, _ in g[3] if t}
    for name, (terms, _, _) in (('objective', obj), ('facts', fact)):
        extra = sorted(set(terms) - known)
        if extra:
            raise SystemExit(f'{name}: model terms not listed in GROUPS: {extra}')
    panels = [('a', '选择题（88,920 个作答，题目随机截距）', 'Multiple-choice (88,920 answers)', obj),
              ('b', 'G400 必答事实（9,936 个观测，文章/题目/事实随机截距）', 'G400 required facts (9,936 observations)', fact)]
    rows, stats = [], []
    for pid, pzh, pen, (terms, lrt, sd) in panels:
        stats.append([pid, 'random_intercept_SD', sd, '', ''])
        for gkey, gzh, gen, levels in GROUPS:
            present = [t for t, _, _ in levels if t and t in terms]
            if not present:
                continue
            chi2, df, p = lrt.get(gkey, ('', '', ''))
            stats.append([pid, gkey, chi2, df, p])
            for term, lzh, len_ in levels:
                if term is None:
                    rows.append([pid, pzh, pen, gkey, gzh, gen, lzh, len_, 1, 1, '', '', '', 1, '', ''])
                elif term in terms:
                    _, o, lo, hi, p = terms[term]
                    rows.append([pid, pzh, pen, gkey, gzh, gen, lzh, len_, 0, o, lo, hi, p, '', int(lo < 0.05), int(hi > 20)])
    head = ['panel', 'panel_zh', 'panel_en', 'group', 'group_zh', 'group_en', 'level_zh', 'level_en', 'is_reference',
            'OR', 'lo95', 'hi95', 'p_wald', 'ref_marker', 'clip_low_at_0.05', 'clip_high_at_20']
    with open(f'{out}/图5_混合效应模型_绘图数据.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)
    with open(f'{out}/图5_混合效应模型_随机效应与似然比检验.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['panel', 'group', 'chi2_or_SD', 'df', 'p'])
        w.writerows(stats)
    print('rows', len(rows), 'stats', len(stats))
    for r in rows:
        if r[14] == 1 or r[15] == 1:
            print('clipped:', r[0], r[3], r[7], r[9], r[10], r[11])


main()
