import csv
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/exports"
OUT.mkdir(parents=True,exist_ok=True)
NUM = ROOT / "analysis/inputs"
LABELS = ROOT / "data/metadata/item_labels.csv"
OUT = OUT / "图2_闭卷准确率_选择题-问答题-专门程度_绘图数据.csv"
MODELS = ["gpt", "gemini", "deepseek", "qwen"]
B = 10_000
SEED = 20261124


def parse_stats():
    txt = (ROOT / "analysis/reference/stats.txt").read_text(encoding="utf-8")
    obj, oe = {}, {}
    for m, e, lo, hi in re.findall(r"^\s+(gpt|gemini|deepseek|qwen)\s+([\d.]+) \[([\d.]+), ([\d.]+)\]$", txt, re.M):
        obj[m] = (float(e), float(lo), float(hi))
    pat = r"^\s+(GK100|G400|self|dep)\s+(gpt|gemini|deepseek|qwen)\s+n=(\d+) FCR ([\d.]+) \[([\d.]+), ([\d.]+)\]"
    for s, m, n, e, lo, hi in re.findall(pat, txt, re.M):
        oe[(s, m)] = (int(n), float(e), float(lo), float(hi))
    assert len(obj) == 4 and len(oe) == 16, (len(obj), len(oe))
    return obj, oe


def cluster_ci(vals, arts, rng):
    """Item-mean with a cluster bootstrap over source articles."""
    if not vals:  # Empty stratum in the frozen table. No resampling draws.
        return (float("nan"),) * 3
    by = defaultdict(list)
    for v, a in zip(vals, arts):
        by[a].append(v)
    keys = list(by)
    sums = np.array([sum(by[k]) for k in keys])
    cnts = np.array([len(by[k]) for k in keys])
    idx = rng.integers(0, len(keys), size=(B, len(keys)))
    boot = sums[idx].sum(1) / cnts[idx].sum(1)
    return float(np.mean(vals)), float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))


def main():
    obj, oe = parse_stats()
    rows = []
    # panel a
    items = list(csv.DictReader(open(NUM / "obj_items.csv", encoding="utf-8")))
    assert len(items) == 7410
    for m in MODELS:
        runs = [np.mean([float(r[f"{m}_r{i}"]) for r in items]) for i in (1, 2, 3)]
        e, lo, hi = obj[m]
        assert abs(np.mean(runs) - e) < 0.0006, (m, runs, e)
        rows.append(dict(panel="a", set="MCQ", subgroup="", spec="", model=m, n=len(items),
                         est=e, lo=lo, hi=hi, run1=runs[0], run2=runs[1], run3=runs[2]))
    # panel b
    for s in ["GK100", "G400", "self", "dep"]:
        for m in MODELS:
            n, e, lo, hi = oe[(s, m)]
            rows.append(dict(panel="b", set=s, subgroup="", spec="", model=m, n=n, est=e, lo=lo, hi=hi))
    # panel c
    spec = {"G-" + r["item_id"]: r["specialization"]
            for r in csv.DictReader(open(LABELS, encoding="utf-8-sig")) if r["dataset"] == "G400"}
    oei = [r for r in csv.DictReader(open(NUM / "oe_items.csv", encoding="utf-8")) if r["set"] == "G400"]
    rng = np.random.default_rng(SEED)
    for m in MODELS:
        mine = [r for r in oei if r["model"] == m]
        assert len(mine) == 400 and abs(np.mean([float(r["fcr"]) for r in mine]) - oe[("G400", m)][1]) < 0.0006
        for sg in ["self", "dep"]:
            for sp in ["multi_source", "single_paper_specific", "general_knowledge"]:
                cell = [r for r in mine if r["subgroup"] == sg and spec[r["pid"]] == sp]
                e, lo, hi = cluster_ci([float(r["fcr"]) for r in cell], [r["article"] for r in cell], rng)
                rows.append(dict(panel="c", set="G400", subgroup=sg, spec=sp, model=m, n=len(cell),
                                 est=round(e, 4), lo=round(lo, 4), hi=round(hi, 4)))
    cols = ["panel", "set", "subgroup", "spec", "model", "n", "est", "lo", "hi", "run1", "run2", "run3"]
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{r[k]:.4f}" if isinstance(r.get(k), float) else r.get(k, "")) for k in cols})
    print(f"wrote {OUT.name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
