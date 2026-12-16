from tables import ROOT, OUT, GENS, table, items, initialize
import csv, json, collections

initialize()
bank = {r["qid"]:r for r in table("results/main/mcq_choices.csv")}
ans = bank
obj = table("data/metadata/item_labels.csv")
ATTR = [('ktype', 'angle1_knowledge_type'), ('spec', 'specialization'), ('expo', 'angle3_exposure_position'),
        ('cons', 'consequence'), ('year', 'year_bin'), ('gk', 'general_knowledge')]
lab = {r['item_id']: r for r in obj}
long = open(OUT / 'objective_long.csv', 'w', newline=''); w = csv.writer(long)
w.writerow(['qid', 'model', 'run', 'correct'] + [a for a, _ in ATTR])
score = collections.defaultdict(dict)
for q, b in bank.items():
    a = ans[q]
    for g in GENS:
        rs = [a[f'{g}_r{k}'] == b['key'] for k in (1, 2, 3)]
        score[q][g] = sum(rs) / 3
        for k, c in zip((1, 2, 3), rs):
            w.writerow([q, g, k, int(c)] + [lab[q][f] for _, f in ATTR])
long.close()
