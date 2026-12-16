from tables import ROOT, OUT, GENS, table, items, initialize
import csv, json, collections

initialize()
num,scop,factspec = {},{},{}
fids = collections.defaultdict(list)
for r in table("data/metadata/fact_attributes.csv"):
    fid = r["fact_id"]
    fids[r["base_id"]].append(fid)
    num[fid] = "numeric" if r["has_numeric_rule"]=="1" else "non_numeric"
    scop[fid] = r["source_scope"]
    factspec[fid] = r["spec"]
I = {r["item_id"]:r for r in table("data/metadata/item_labels.csv")}
ktype = {r["item_id"]:r["ktype_merged"] for r in table("data/metadata/subjective_ktype_merged.csv")}
art, subg = {}, {}
for r in items():
    art[r["base_id"]] = r["article"]
    subg[r["base_id"]] = r.get("subgroup","GK100")
rows = nolabel = 0
out = open(OUT / "facts_long.csv","w",newline="")
w = csv.writer(out)
w.writerow(['model', 'run', 'qid', 'set', 'subgroup', 'article', 'fact_id', 'correct',
            'numeric', 'scope', 'spec', 'ktype', 'expo', 'cons', 'year'])
for u in table("results/main/per_unit.csv"):
    if u['set'] not in ('G400', 'GK100') or u['is_first'] != 'True':
        continue
    qid = u['base_id']
    labs = {x['fact_id']: x['label'] for x in json.loads(u['fact_labels'] or '[]')}
    r = I[qid]
    kt = ktype[qid]
    for fid in fids[qid]:
        if fid not in labs:
            nolabel += 1; continue
        w.writerow([u['gen'], u['run'], qid, u['set'], subg[qid], art[qid], fid,
                    int(labs[fid] == 'CORRECT'), num[fid], scop[fid],
                    factspec.get(fid, 'unknown'), kt,
                    r['angle3_exposure_position'], r['consequence'], r['year_bin']])
        rows += 1
out.close()
if nolabel: raise ValueError("Missing fact labels")
