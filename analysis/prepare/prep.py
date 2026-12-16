from tables import ROOT, OUT, GENS, table, items, initialize
import csv, json, collections

initialize()
bank = {r["qid"]:r for r in table("results/main/mcq_choices.csv")}
ans = bank
think = {r["qid"]:r["qwen_think_r1"] for r in table("results/qwen_thinking/mcq_choices.csv")}
subs = table("data/metadata/subsets.csv")
spec_obj = {r["id"] for r in subs if r["subset"]=="objective_specialist50"}
spec_g = {r["id"] for r in subs if r["subset"]=="g400_specialist50"}
with open(OUT / 'obj_items.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['qid', 'ktype', 'key', 'specialist'] + [f'{g}_r{k}' for g in GENS for k in (1, 2, 3)] + ['qwen_think'])
    for q, b in bank.items():
        a = ans[q]; key = b['key']
        w.writerow([q, b['subtype'], key, int(q in spec_obj)] +
                   [int(a[f'{g}_r{k}'] == key) for g in GENS for k in (1, 2, 3)] + [int(think[q] == key)])

grp, art = {}, {}
for r in items():
    pid = r["presentation_id"]
    grp[pid] = r.get("subgroup","GK100")
    art[pid] = r["article"]
units = table("results/main/per_unit.csv") + table("results/qwen_thinking/per_unit.csv")
acc = collections.defaultdict(lambda: collections.defaultdict(list))
for u in units:
    m = 'qwen_think' if u['gen'] == 'qwen_think' else u['gen']
    k = (m, u['presentation_id'])
    if u['is_final'] == 'True':
        acc[k]['fcr'].append(float(u['fcr'])); acc[k]['fully'].append(float(u['category'] == 'FULLY_CORRECT'))
        acc[k]['refusal_final'].append(float(u['category'] == 'REFUSAL'))
        acc[k]['run_fcr_' + u['run']].append(float(u['fcr']))
    if u['is_first'] == 'True':
        acc[k]['fcr_first'].append(float(u['fcr']))
        acc[k]['refusal_first'].append(float(u['category'] == 'REFUSAL'))
        acc[k]['subst_first'].append(float(int(u['contradicted']) > 0))
        acc[k]['answered_first'].append(float(u['category'] != 'REFUSAL'))
        acc[k]['fully_answered_first'].append(float(u['category'] == 'FULLY_CORRECT'))
with open(OUT / 'oe_items.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['model', 'pid', 'set', 'subgroup', 'article', 'specialist', 'n_runs', 'fcr', 'fully', 'refusal_final',
                'fcr_first', 'refusal_first', 'subst_first', 'answered_first_sum', 'fully_answered_first_sum', 'fcr_median'])
    for (m, pid), v in sorted(acc.items()):
        mean = lambda x: sum(x) / len(x)
        runs = sorted(x for kk, vv in v.items() if kk.startswith('run_fcr_') for x in vv)
        med = runs[len(runs) // 2] if runs else ''
        w.writerow([m, pid, 'GK100' if grp[pid] == 'GK100' else 'G400', grp[pid], art[pid], int(pid in spec_g), len(v['fcr']),
                    mean(v['fcr']), mean(v['fully']), mean(v['refusal_final']), mean(v['fcr_first']),
                    mean(v['refusal_first']), mean(v['subst_first']), sum(v['answered_first']), sum(v['fully_answered_first']), med])
