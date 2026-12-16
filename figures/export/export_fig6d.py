from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/exports"
OUT.mkdir(parents=True,exist_ok=True)
import csv

keep = set()
for r in csv.DictReader(open(ROOT / 'data/metadata/item_labels.csv', encoding='utf-8-sig')):
    if r['item_kind'] == 'objective':
        keep.add(r['item_id'])
rows = [r for r in csv.DictReader(open(ROOT / 'results/main/mcq_choices.csv')) if r['qid'] in keep]
models = ['gpt', 'gemini', 'deepseek', 'qwen']

def pat(r, m):
    a,b,c = r[f'{m}_r1'], r[f'{m}_r2'], r[f'{m}_r3']
    if a==b==c: return 'stable_correct' if a==r['key'] else 'stable_wrong'
    return 'unstable'

out = open(OUT / '图6d_三遍稳定性_绘图数据.csv','w',newline='',encoding='utf-8')
w = csv.writer(out)
w.writerow(['model','n_questions','n_stable_correct','pct_stable_correct','n_stable_wrong','pct_stable_wrong','n_unstable','pct_unstable','n_same3','pct_same3'])
n = len(rows)
assert len(keep)==len({r["qid"] for r in rows})==n==7410
for m in models:
    sc = sum(1 for r in rows if pat(r,m)=='stable_correct')
    sw = sum(1 for r in rows if pat(r,m)=='stable_wrong')
    un = n - sc - sw
    w.writerow([m,n,sc,f'{sc/n*100:.4f}',sw,f'{sw/n*100:.4f}',un,f'{un/n*100:.4f}',sc+sw,f'{(sc+sw)/n*100:.4f}'])
out.close()

# 分层（按知识类型），供文字使用
out2 = open(OUT / '图6d_三遍稳定性_分层_绘图数据.csv','w',newline='',encoding='utf-8')
w2 = csv.writer(out2)
w2.writerow(['subtype','model','n_questions','pct_stable_correct','pct_stable_wrong','pct_unstable'])
for st in ['method','numeric','conclusion']:
    sub=[r for r in rows if r['subtype']==st]; ns=len(sub)
    for m in models:
        sc = sum(1 for r in sub if pat(r,m)=='stable_correct')
        sw = sum(1 for r in sub if pat(r,m)=='stable_wrong')
        un = ns-sc-sw
        w2.writerow([st,m,ns,f'{sc/ns*100:.4f}',f'{sw/ns*100:.4f}',f'{un/ns*100:.4f}'])
out2.close()
print('written')
print(open(OUT / '图6d_三遍稳定性_绘图数据.csv').read())
