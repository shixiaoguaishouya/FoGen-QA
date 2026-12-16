"""Rebuild the human reference and matched model scores, keeping the frozen row order."""
import csv
from statistics import mean
from tables import ROOT, GENS, items, table

from collections import defaultdict
by_item = defaultdict(list)
for v in table("results/human/scores.csv"):
    by_item[v["qid"]].append(float(v["score"]) if v["category"] else int(v["score"]))
assert len(by_item)==125 and all(len(v)==6 for v in by_item.values())
path = ROOT / "work/analysis/paired_long.csv"
path.parent.mkdir(parents=True,exist_ok=True)
r = [{"qid":q,"score":mean(v)} for q,v in by_item.items()]
if len(r) != 125 or len({x["qid"] for x in r}) != 125:
    raise ValueError("Expected one human mean for each of the 125 comparison items.")
mc = {x["qid"]:x for x in table("analysis/inputs/obj_items.csv")}
oe = {x["presentation_id"]:x for x in items()}
by_model = defaultdict(list)
for u in table("results/main/per_unit.csv"):
    if u["is_first"]=="True":
        by_model[u["presentation_id"],u["gen"]].append(float(u["fcr"]))
data = []
for x in r:
    q = x["qid"]
    if q in mc:
        key = ["MCQ","MCQ",q,q.split(":")[0]]
        scores = [mean(int(mc[q][f"{model}_r{n}"]) for n in (1,2,3)) for model in GENS]
    else:
        row = oe[q]
        key = ["G400" if "subgroup" in row else "GK100",row.get("subgroup","GK100"),q,row["article"]]
        scores = [mean(by_model[(q,model)]) for model in GENS]
    data.append([*key,"human",x["score"]])
    data.extend([*key,m,v] for m,v in zip(GENS,scores))
order = {(v["qid"],v["grp"]):i for i,v in enumerate(table("analysis/inputs/paired_long.csv"))}
data.sort(key=lambda x:order[x[2],x[4]])
with path.open("w",newline="",encoding="utf-8") as stream:
    w = csv.writer(stream)
    w.writerow(["set","subgroup","qid","article","grp","score"])
    w.writerows(data)
