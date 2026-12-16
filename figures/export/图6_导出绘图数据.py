import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/exports"
OUT.mkdir(parents=True,exist_ok=True)
CODES = ROOT / "results/error_types.csv"
MODELS = ["gpt", "gemini", "deepseek", "qwen"]
CATS = ["FULLY_CORRECT", "PARTIALLY_CORRECT", "INCORRECT", "REFUSAL"]
TYPES = ["ENTITY", "NUMERIC", "CONCEPT", "OVERGENERAL", "DIRECTION", "OTHER"]


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print(name, len(rows), "rows")


def main():
    grp = {}
    for line in open(ROOT / "data/questions" / "g400.jsonl", encoding="utf-8"):
        r = json.loads(line)
        grp[r["presentation_id"]] = "self" if r["o_status"] == "SELECTED_FINAL" else "dep"
    units = [u
             for u in csv.DictReader(open(ROOT / "results/main/per_unit.csv", encoding="utf-8"))
             if u["set"] in ("G400", "GK100") and u["gen"] in MODELS]

    # 6a: first answers
    rows = []
    for cond in ("GK100", "self", "dep"):
        for m in MODELS:
            g = [u for u in units if u["gen"] == m and u["is_first"] == "True"
                 and (u["set"] == "GK100" if cond == "GK100" else u["set"] == "G400" and grp[u["presentation_id"]] == cond)]
            c = Counter(u["category"] for u in g)
            rows.append([cond, m, len(g)] + [c[k] for k in CATS] + [round(100 * c[k] / len(g), 2) for k in CATS])
    write("图6a_首答行为构成_绘图数据.csv",
          ["condition", "model", "n"] + [f"n_{k.lower()}" for k in CATS] + [f"pct_{k.lower()}" for k in CATS], rows)

    # 6b: G400 follow-up answers (second stage = not first, final)
    rows = []
    for m in MODELS:
        g = [u for u in units if u["gen"] == m and u["set"] == "G400" and u["is_first"] == "False"]
        first = [u for u in units if u["gen"] == m and u["set"] == "G400" and u["is_first"] == "True"]
        final = [u for u in units if u["gen"] == m and u["set"] == "G400" and u["is_final"] == "True"]
        c = Counter(u["category"] for u in g)
        rows.append([m, len(g)] + [c[k] for k in CATS] + [round(100 * c[k] / len(g), 2) if g else "" for k in CATS]
                    + [round(100 * sum(u["category"] == "REFUSAL" for u in first) / len(first), 2),
                       round(100 * sum(u["category"] == "REFUSAL" for u in final) / len(final), 2)])
    write("图6b_追问后结果_绘图数据.csv",
          ["model", "n_followup"] + [f"n_{k.lower()}" for k in CATS] + [f"pct_{k.lower()}" for k in CATS]
          + ["pct_first_refusal_g400", "pct_final_refusal_g400"], rows)

    # 6c / 6d: error types
    codes = list(csv.DictReader(open(CODES, encoding="utf-8")))
    c = Counter(r["type"] for r in codes)
    write("图7a_错误类型总体_绘图数据.csv", ["etype", "n", "share_pct"],
          [[t, c[t], round(100 * c[t] / len(codes), 2)] for t in TYPES])
    rows = []
    for scope, key, levels in (("fact", "has_numeric_rule", ["yes", "no"]), ("model", "gen", MODELS)):
        for lv in levels:
            s = [r for r in codes if r[key] == lv]
            cc = Counter(r["type"] for r in s)
            rows += [[scope, lv, len(s), t, cc[t], round(100 * cc[t] / len(s), 2)] for t in TYPES]
    write("图7b_错误类型_按事实与模型_绘图数据.csv", ["scope", "level", "n_total", "etype", "n", "share_pct"], rows)


if __name__ == "__main__":
    main()
