import csv
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/exports"
OUT.mkdir(parents=True,exist_ok=True)
BANK = ROOT / "data/questions/mcq.csv"
LABELS = ROOT / "data/metadata/articles.csv"
TYPES = ["method", "numeric", "conclusion"]
DIMS = {
    "marker": ["autosomal_STR", "SNP", "Y_STR", "mtDNA", "X_STR", "InDel", "RNA", "DNA_methylation", "microbiome",
               "microhaplotype"],
    "platform": ["capillary_electrophoresis", "qPCR_digital_PCR", "MPS_NGS", "microarray", "mass_spectrometry",
                 "rapid_DNA"],
    "application": ["population_genetics", "individual_identification_database",
                    "extraction_quantification_sample_quality", "kinship_parentage",
                    "statistics_evidence_interpretation", "mixture_interpretation", "quality_assurance_proficiency",
                    "body_fluid_identification", "ancestry_inference", "species_nonhuman_DNA", "DNA_transfer_trace",
                    "disaster_remains_identification", "appearance_prediction", "age_estimation", "FIGG"],
}
FIELD = {"marker": "genetic_markers", "platform": "technology_platforms", "application": "applications"}
PERIODS = [("2005–2014", 2004, 2014), ("2015–2025", 2015, 2025)]


def jl(s):
    try:
        return json.loads(s) if s else []
    except ValueError:
        return [s]


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(name, len(rows), "rows")


def main():
    bank = list(csv.DictReader(open(BANK, encoding="utf-8-sig")))
    assert len(bank) == 7410

    # 1a: year x type
    c = Counter((max(int(r["crossref_year"]), 2005), r["subtype"]) for r in bank)
    ss = Counter(max(int(r["crossref_year"]), 2005) for r in bank if "fsigss" in r["doi"].lower())
    bins = [(2005, 2009), (2010, 2014), (2015, 2019), (2020, 2025)]
    rows = []
    for y in range(2005, 2026):
        p = next(f"{a}–{b}" for a, b in bins if a <= y <= b)
        rows.append([y, p] + [c[(y, t)] for t in TYPES] + [sum(c[(y, t)] for t in TYPES), ss[y]])
    assert sum(r[5] for r in rows) == 7410
    write("图1a_题库年份分布_绘图数据.csv", ["year", "period"] + [f"n_{t}" for t in TYPES] + ["n_total", "n_fsig_supplement"], rows)

    # 1b/1c: coverage network
    lab = {r["doc_id"]: r for r in csv.DictReader(open(LABELS, encoding="utf-8-sig"))}
    node_rows, edge_rows = [], []
    order = [(d, l) for d, ls in DIMS.items() for l in ls]
    for pname, lo, hi in PERIODS:
        docs = [lab[r["doc_id"]] for r in bank if lo <= int(r["crossref_year"]) <= hi]
        docs = [d for d in docs if d["model_status"] in ("ok", "manual")]
        n = len(docs)
        sets = [{(dim, v) for dim, f in FIELD.items() for v in jl(d[f]) if v in DIMS[dim]} for d in docs]
        cnt = Counter(x for s in sets for x in s)
        pair = Counter(p for s in sets for p in combinations(sorted(s, key=order.index), 2))
        node_rows += [[pname, n, dim, l, cnt[(dim, l)], round(100 * cnt[(dim, l)] / n, 3)] for dim, l in order]
        edge_rows += [[pname, n, a[0], a[1], b[0], b[1], k, round(100 * k / n, 3)] for (a, b), k in pair.items()]
    write("图1bc_覆盖面共现网络_节点.csv", ["period", "n_articles", "dimension", "label", "n", "share_pct"], node_rows)
    write("图1bc_覆盖面共现网络_连线.csv",
          ["period", "n_articles", "dim_a", "label_a", "dim_b", "label_b", "n", "share_pct"], edge_rows)


if __name__ == "__main__":
    main()
