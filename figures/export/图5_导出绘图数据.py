import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/exports"
OUT.mkdir(parents=True,exist_ok=True)
SRC = ROOT / "work/fig5_stage1"
STEM = "图5_混合效应模型_选择题与事实层"
Z95, Z50 = 1.959964, 0.674490


def main():
    rows = list(csv.DictReader(open(SRC / "图5_混合效应模型_绘图数据.csv", encoding="utf-8-sig")))
    out = []
    for r in rows:
        ref = r["is_reference"] == "1"
        o = float(r["OR"])
        if ref:
            out.append([r["panel"], r["group"], r["level_en"], 1, 1, "", "", "", "", ""])
            continue
        lo, hi = float(r["lo95"]), float(r["hi95"])
        se = (math.log(hi) - math.log(lo)) / (2 * Z95)                       # natural-log scale
        assert abs(math.log(o) - (math.log(lo) + math.log(hi)) / 2) < 0.01, r  # Wald CI is symmetric on the log scale
        out.append([r["panel"], r["group"], r["level_en"], 0, o, lo, hi,
                    round(math.exp(math.log(o) - Z50 * se), 4), round(math.exp(math.log(o) + Z50 * se), 4),
                    round(se / math.log(10), 5)])
    with open(OUT / f"{STEM}_绘图数据.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["panel", "group", "level", "is_reference", "OR", "lo95", "hi95", "lo50", "hi50", "se_log10"])
        w.writerows(out)
    lrt = [r for r in csv.DictReader(open(SRC / "图5_混合效应模型_随机效应与似然比检验.csv", encoding="utf-8-sig"))
           if r["group"] != "random_intercept_SD"]
    with open(OUT / f"{STEM}_似然比检验.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["panel", "group", "chi2", "df", "p"])
        w.writerows([[r["panel"], r["group"], r["chi2_or_SD"], r["df"], r["p"]] for r in lrt])
    print(len(out), "levels;", len(lrt), "tests")


if __name__ == "__main__":
    main()
