import csv
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/exports"
OUT.mkdir(parents=True,exist_ok=True)
J = ROOT / "results"
CATS = ["FULLY_CORRECT", "PARTIALLY_CORRECT", "INCORRECT", "REFUSAL"]


def load(d):
    return list(csv.DictReader(open(J / d / "per_unit.csv", encoding="utf-8")))


def main():
    v1, qw = load("main"), load("main")
    r1, r2 = load("relaxed/qwen_v1"), load("relaxed/gpt_v2")
    gpt_ids = {r["base_id"] for r in r2}
    qwen_ids = {r["base_id"] for r in r1 if r["gen"] == "qwen"}

    def final(rows, gen, ids):
        return {(r["base_id"], r["run"]): r for r in rows
                if r["gen"] == gen and r["set"] == "G400" and r["base_id"] in ids and r["is_final"] == "True"}

    conds = [("gpt", "original", "GPT original", final(v1, "gpt", gpt_ids)),
             ("gpt", "relaxed", "GPT relaxed", final(r2, "gpt", gpt_ids)),
             ("qwen", "original", "Qwen original", final(qw, "qwen", qwen_ids)),
             ("qwen", "relaxed", "Qwen relaxed", final(r1, "qwen", qwen_ids))]

    rows = []
    for gen, prompt, label, d in conds:
        n = len(d)
        c = Counter(r["category"] for r in d.values())
        fcr = 100 * sum(float(r["fcr"]) for r in d.values()) / n
        assert n % 3 == 0 and len({k[0] for k in d}) * 3 == n, (label, n)
        for cat in CATS:
            rows.append(dict(panel="a", gen=gen, prompt=prompt, label=label, category=cat,
                             n=c.get(cat, 0), total=n, share=round(100 * c.get(cat, 0) / n, 2),
                             fcr=round(fcr, 2)))
    with open(OUT / "图6c_构成_绘图数据.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    rows = []
    for gen, a, b, ids in (("gpt", final(v1, "gpt", gpt_ids), final(r2, "gpt", gpt_ids), gpt_ids),
                           ("qwen", final(qw, "qwen", qwen_ids), final(r1, "qwen", qwen_ids), qwen_ids)):
        keys = sorted(set(a) & set(b))
        assert len(keys) == len(ids) * 3, (gen, len(keys), len(ids))
        ref = [k for k in keys if a[k]["category"] == "REFUSAL"]
        m = Counter(b[k]["category"] for k in ref)
        for cat in CATS:
            rows.append(dict(panel="b", gen=gen, source="REFUSAL", target=cat,
                             n=m.get(cat, 0), total=len(ref), share=round(100 * m.get(cat, 0) / len(ref), 2)))
        print(gen, "refused pairs", len(ref), dict(m))
    with open(OUT / "图6c_转移_绘图数据.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print("wrote", OUT.name)


if __name__ == "__main__":
    main()
