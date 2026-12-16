import csv, json, statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/exports"
OUT.mkdir(parents=True,exist_ok=True)
OUT = OUT / "图3_人类与模型_绘图数据_v2.csv"
path = ROOT / "analysis/inputs/paired_long.csv"
if not path.is_file():
    raise SystemExit("Missing frozen comparison table.")
with path.open(encoding="utf-8-sig", newline="") as f:
    authorized = [r for r in csv.DictReader(f) if r["grp"]=="human" and r["set"] in ("GK100","G400")]
human = {r["qid"]:float(r["score"]) for r in authorized}
assert len(authorized)==len(human)==75
hset = {r["qid"]:r["set"] for r in authorized}
hsg = {r["qid"]:r["subgroup"] for r in authorized}
def grp(q):
    s = hset[q]
    return [s] + (['self' if hsg[q] in ('self','self_contained') else 'dep'] if s == 'G400' else [])


out = []
for g in ('GK100', 'G400', 'self', 'dep'):
    qs = [q for q in human if g in grp(q)]
    out.append(('h', g, 'panelmean', statistics.mean(human[q] for q in qs), '', len(qs)))

for m in ('gpt','gemini','deepseek','qwen'):
    per = defaultdict(list)
    for r in csv.DictReader(open(ROOT / 'results/main/per_unit.csv')):
        if r['gen'] == m and r['is_first'] == 'True' and r['set'] in ('GK100', 'G400') \
                and r['presentation_id'] in human:
            per[r['presentation_id']].append(float(r['fcr']))
    assert set(per) == set(human), (m, len(per))
    for g in ('GK100', 'G400', 'self', 'dep'):
        qs = [q for q in human if g in grp(q)]
        out.append(('m', g, m, statistics.mean(statistics.mean(per[q]) for q in qs),
                    statistics.mean(max(per[q]) for q in qs), len(qs)))

with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['panel', 'set', 'grp', 'est', 'est_best', 'nq'])
    for r in out:
        w.writerow([r[0], r[1], r[2], round(r[3], 4), '' if r[4] == '' else round(r[4], 4), r[5]])
for r in out:
    print(r[0], r[1], r[2], round(r[3], 3), r[4] if r[4] == '' else round(r[4], 3), r[5])
