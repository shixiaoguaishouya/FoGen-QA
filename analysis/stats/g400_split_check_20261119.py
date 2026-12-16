"""Reported comparison of final FCR for GK100 and G400 without numeric rules."""
import csv, json, collections
from pathlib import Path
root=Path(__file__).resolve().parents[2]
G=['gpt','gemini','deepseek','qwen']
def read(name):
    with (root / name).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f]
gk=[r['presentation_id'] for r in read('data/questions/gk100.jsonl')]
with (root/'data/metadata/fact_attributes.csv').open(encoding='utf-8') as f:
    numeric={r['base_id'] for r in csv.DictReader(f) if r['has_numeric_rule']=='1'}
nn=[r['presentation_id'] for r in read('data/questions/g400.jsonl') if r['base_id'] not in numeric]
sc=collections.defaultdict(list)
with (root/'results/main/per_unit.csv').open(encoding='utf-8') as f:
    for r in csv.DictReader(f):
        if r['is_final']=='True':
            sc[r['gen'],r['presentation_id']].append(float(r['fcr']))
def item(gen,pid): v=sc[(gen,pid)]; return sum(v)/len(v)
def m(gen,pids): return sum(item(gen,p) for p in pids)/len(pids)
print(f'G400 non-numeric n={len(nn)} '+' '.join(f'{gen} {m(gen,nn):.3f}' for gen in G))
print('GK100 all            '+' '.join(f'{gen} {m(gen,list(gk)):.3f}' for gen in G))
