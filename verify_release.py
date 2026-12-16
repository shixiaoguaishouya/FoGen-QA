"""Verify local files, join keys and coverage. No model calls, scoring or fitting."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(ok, name):
    if not ok:
        raise ValueError("Check failed: " + name)


def rows(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as stream:
        if str(path).endswith(".jsonl"):
            yield from (json.loads(line) for line in stream if line.strip())
        else:
            yield from csv.DictReader(stream)


def indexed(path, key, count):
    result = {}
    for row in rows(path):
        identity = row[key]
        require(identity and identity not in result, path + " unique " + key)
        result[identity] = row
    require(len(result) == count, path + " count")
    return result


def check_bank(mc, keys, mapping, facts, articles, labels):
    """Check the English input schemas, references and grading fields without scoring."""
    objective = indexed("data/inputs/mcq.jsonl", "qid", 7410)
    opened = indexed("data/inputs/open.jsonl", "id", 500)
    gold = indexed("data/scoring/open_answers.jsonl", "presentation_id", 500)
    sets = indexed("data/scoring/base_factset.jsonl", "base_id", 500)
    require(objective.keys() == mc.keys() == keys.keys(), "MCQ input coverage")
    for qid, row in objective.items():
        require(set(row) == {"qid", "stem", "options"} and row["stem"].strip(), "MCQ input fields")
        options = row["options"]
        require(list(options) == list("ABCD") and all(x.strip() for x in options.values()), "A-D inputs")
        require(keys[qid]["key"] in options, "answer key")
    require(opened.keys() == mapping.keys() == gold.keys(), "open input coverage")
    require(sets.keys() == {m["base_id"] for m in mapping.values()}, "grading coverage")
    for pid, row in opened.items():
        base = mapping[pid]["base_id"]
        require(set(row) == {"id", "set", "question_en"} and row["question_en"].strip(), "open fields")
        require(row["set"] == labels[base]["dataset"].lower(), "open dataset")
        answer = gold[pid]
        require(set(answer) == {"presentation_id", "base_id", "gold_answer_en"}, "reference fields")
        require(answer["base_id"] == base and answer["gold_answer_en"].strip(), "reference alignment")
        text = row["question_en"]
        if row["set"] == "g400":
            doi = articles[labels[base]["doc_id"]]["doi"]
            require(text.splitlines()[-1].strip().lower() == "source doi: " + doi.lower(), "source line")
        else:
            require(row["set"] == "gk100" and "source doi:" not in text.lower(), "GK100 source")
    seen = set()
    for base, row in sets.items():
        require(set(row) == {"base_id", "facts"} and row["facts"], "fact list")
        for n, fact in enumerate(row["facts"], 1):
            require(set(fact) == {"fact_id", "required_fact_en", "accepted_equivalents", "numeric_rule"},
                    "fact fields")
            fid = fact["fact_id"]
            attr = facts[fid]
            require(fid not in seen and attr["base_id"] == base and int(attr["fact_order"]) == n, "fact link")
            seen.add(fid)
            require(fact["required_fact_en"].strip() and isinstance(fact["accepted_equivalents"], list)
                    and all(isinstance(x, str) for x in fact["accepted_equivalents"]), "fact text")
            require(fact["numeric_rule"].strip() and (fact["numeric_rule"] != "not_applicable") ==
                    (attr["has_numeric_rule"] == "1"), "numeric rule")
    require(seen == facts.keys(), "all 969 facts")


def verify():
    manifest = json.loads((ROOT / "release_manifest.json").read_text(encoding="utf-8"))
    files = manifest["files"]
    require(len(files) == len({entry["path"] for entry in files}), "manifest uniqueness")
    for entry in files:
        path = ROOT / entry["path"]
        require(path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(ROOT), entry["path"])
        payload = path.read_bytes()
        require(hashlib.sha256(payload).hexdigest() == entry["sha256"], entry["path"])
        if path.suffix in {".csv", ".jsonl"}:
            require(b"[WITHHELD]" not in payload, "unexpected text omission in " + entry["path"])
        if "records" in entry:
            require(sum(1 for _ in rows(path)) == entry["records"], entry["path"])
    mc = indexed("data/questions/mcq.csv", "qid", 7410)
    keys = indexed("data/scoring/mcq_keys.csv", "qid", 7410)
    g = indexed("data/questions/g400.jsonl", "base_id", 400)
    k = indexed("data/questions/gk100.jsonl", "base_id", 100)
    labels = indexed("data/metadata/item_labels.csv", "item_id", 7910)
    articles = indexed("data/metadata/articles.csv", "doc_id", 7458)
    require(set(mc) == set(keys) and set(mc) | set(g) | set(k) == set(labels), "item coverage")
    require(Counter(x["subgroup"] for x in g.values()) == {"self": 200, "dep": 200}, "G400 strata")
    require(len({r["doi"].strip().lower() for r in articles.values()}) == 7458, "unique DOIs")
    require({r["doc_id"] for r in labels.values()} == set(articles), "articles")
    mapping = indexed("data/scoring/presentation_fact_map.csv", "presentation_id", 500)
    merged = indexed("data/metadata/subjective_ktype_merged.csv", "item_id", 500)
    require(set(merged) == set(g) | set(k), "knowledge type keys")
    for base, r in (g | k).items():
        link = mapping[r["presentation_id"]]
        require(link["base_id"] == link["factset_base_id"] == base, "mapping")
        require(r["article"] == articles[r["doc_id"]]["article"], "article grouping")
    evidence = set()
    for row in rows("data/metadata/evidence_index.csv"):
        item = row["item_id"]
        require(row["doc_id"] == labels[item]["doc_id"], "evidence source")
        evidence.add((item, row["evidence_id"]))
    require(len(evidence) == 8097, "evidence keys")
    facts = indexed("data/metadata/fact_attributes.csv", "fact_id", 969)
    by_item = defaultdict(set)
    for fid, row in facts.items():
        base = row["base_id"]
        by_item[base].add(fid)
        for eid in json.loads(row["reference_evidence_ids"]):
            require((base,eid) in evidence, "fact references")
    require(set(by_item) == set(merged), "fact coverage")
    require(sum(r["has_numeric_rule"] == "1" for r in facts.values()) == 227, "numeric flag coverage")
    check_bank(mc, keys, mapping, facts, articles, labels)
    arms = {"gpt", "gemini", "deepseek", "qwen"}
    for group, models, repeats in [("main",arms,3), ("qwen_thinking",{"qwen_think"},1)]:
        base = "results/" + group
        choices = indexed(base + "/mcq_choices.csv", "qid", 7410)
        require(set(choices) == set(mc), "MCQ choices")
        seen = set()
        for r in rows(base + "/answers/objective.csv"):
            q, gen, run = r["id"], r["gen"], r["run"]
            require(gen in models and run in {"run" + str(i+1) for i in range(repeats)}, "MCQ run")
            require(choices[q][gen + "_r" + run[-1]] == r["final_choice"], "MCQ response join")
            require(choices[q]["key"] == keys[q]["key"], "MCQ key join")
            require((q,gen,run) not in seen, "duplicate MCQ response")
            seen.add((q,gen,run))
        require(len(seen) == 7410 * len(models) * repeats, "MCQ run coverage")
    subsets = defaultdict(set)
    for row in rows("data/metadata/subsets.csv"):
        subsets[row["subset"]].add(row["id"])
    errors = set()
    first_facts = set()
    for name, n, stages, nf, models, runs in [
        ("main",6000,7193,14135,arms,3),
        ("relaxed/gpt_v2",318,461,992,{"gpt"},3),
        ("relaxed/qwen_v1",186,186,351,{"qwen"},3),
        ("qwen_thinking",500,502,975,{"qwen_think"},1),
    ]:
        base = "results/" + name
        ids = subsets[name.replace("/","_")] if name.startswith("relaxed") else set(mapping)
        answers = {}
        for r in rows(base + "/answers/subjective.csv"):
            key = (r["gen"],r["run"],r["id"])
            require(key not in answers and key[0] in models and key[2] in ids, name + " run keys")
            require(key[1] in {"run" + str(i+1) for i in range(runs)}, name + " run")
            answers[key] = int(r["stage_used"])
        require(len(answers) == n == len(ids)*len(models)*runs, name + " coverage")
        wanted = {(key,stage) for key,v in answers.items() for stage in range(1,v+1)}
        total = 0
        for r in rows(base + "/per_unit.csv"):
            key = (r["gen"],r["run"],r["presentation_id"])
            stage = int(r["stage"])
            wanted.remove((key,stage))
            require((r["is_first"]=="True") == (stage==1), "first flag")
            require((r["is_final"]=="True") == (stage==answers[key]), "final flag")
            item = r["base_id"]
            require(item == mapping[key[2]]["base_id"], "score mapping")
            fl = json.loads(r["fact_labels"])
            require({f["fact_id"] for f in fl} == by_item[item] and len(fl)==len(by_item[item]), "fact set")
            total += len(fl)
            for f in fl:
                require(set(f)=={"fact_id","label"}, "text-free label")
                if name=="main" and stage==1:
                    first_facts.add((key[0],key[1],item,f["fact_id"]))
                    if item in g and f["label"]=="CONTRADICTED":
                        errors.add((*key,item,f["fact_id"]))
        require(not wanted and total == nf and sum(answers.values()) == stages, name + " stage coverage")
    coded = {(r["gen"],r["run"],r["presentation_id"],r["base_id"],r["fact_id"]) for r in rows("results/error_types.csv")}
    require(len(coded)==2388 and coded==errors, "error codes")
    long = {(r["model"],r["run"],r["qid"],r["fact_id"]) for r in rows("analysis/inputs/facts_long.csv")}
    require(long==first_facts and len(long)==11628, "first-answer fact joins")
    require(len({(r["qid"],r["model"],r["run"]) for r in rows("analysis/inputs/objective_long.csv")})==88920,"MCQ long keys")
    pairs = indexed("results/validation/repeat_units.csv","pair_id",150)
    repeat = list(rows("results/validation/repeat_fact_pairs.csv"))
    require({r["pair_id"] for r in repeat} == set(pairs) and len(repeat)==293, "repeat validation")
    participants = Counter()
    hq = set()
    for x in rows('results/human/responses.csv'):
        q = x['qid']
        person = x['participant_id']
        require((person,q) not in hq, 'human duplicate')
        hq.add((person,q))
        require(q in mc or q in mapping, 'human item')
        participants[person,x['task'],x['subgroup']] += 1
    for i in range(1,7):
        for ds,sg,n in [('MCQ','',50),('GK100','',25),('G400','self_contained',25),('G400','source_dependent',25)]:
            require(participants[f'P{i:02}',ds,sg]==n,'human sample')
    require(len(hq)==750 and len({q for _,q in hq})==125, 'shared sample')
    require(hq=={(v['participant_id'],v['qid']) for v in rows('results/human/scores.csv')}, 'human scores')
    expected={(person,q,f) for person,q in hq if q in mapping for f in by_item[mapping[q]['base_id']]}
    observed={(v['participant_id'],v['qid'],v['fact_id']) for v in rows('results/human/fact_scores.csv')}
    require(len(expected)==942 and observed==expected,'human fact coverage')
    require(len(list(rows('results/validation/expert_pairs.csv')))==358,'expert pairs')
    runs=json.loads((ROOT/'results/run_metadata.json').read_text())
    names={'gpt':'gpt-6.1-sol','gemini':'gemini-3.8-flash','deepseek':'deepseek-flash',
           'qwen':'Qwen/Qwen3.8-27B','qwen_think':'Qwen/Qwen3.8-27B'}
    require(len(runs['runs'])==32,'model batches')
    for batch in runs['runs']:
        require(batch['model']==names[batch['gen']],'requested model')
        for key, sha in batch['prompt_sha256'].items():
            group='relaxed' if batch['condition'].startswith('relaxed/') and key.startswith('subjective') else 'main'
            path=ROOT/'evaluation/prompts'/group/(key+'.txt')
            require(hashlib.sha256(path.read_bytes()).hexdigest()==sha,'prompt digest')
    judge=next((ROOT/'evaluation/prompts/judge').glob('*.md'))
    for obj in runs['judging']:
        require(obj['instructions_sha256']==hashlib.sha256(judge.read_bytes()).hexdigest(),'judge digest')
    displays=list(rows('source_data/index.csv'))
    require(len(displays)==30,'17 figure CSVs and 13 table CSVs')
    for rec in displays:
        require(len(list(rows(rec['file'])))==int(rec['records']),rec['file'])
        for k in ['analysis_script','plot_script']:
            for name in rec[k].split('|'):
                if name: require((ROOT/name).is_file(),name)
    print(f"Verified {len(files)} files and 7,910 item keys. All expected model, fact and validation joins match.")


if __name__ == "__main__":
    verify()
