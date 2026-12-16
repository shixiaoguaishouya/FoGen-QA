"""Optional expert agreement. Requires authorized paired ratings."""
import argparse, csv
from collections import Counter
LABELS = ("correct","missing","contradicted")
def kappa(ps, binary=False):
    n = len(ps)
    if binary:
        pairs = [(p['human'] == 'correct', p['judge'] == 'correct') for p in ps]
        po = sum(a == b for a, b in pairs) / n
        ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
        pe = sum(ca[k] * cb[k] for k in (True, False)) / n / n
    else:
        po = sum(p['human'] == p['judge'] for p in ps) / n
        ca, cb = Counter(p['human'] for p in ps), Counter(p['judge'] for p in ps)
        pe = sum(ca[l] * cb[l] for l in LABELS) / n / n
    return po, (po - pe) / (1 - pe)



if __name__ == "__main__":
    with open("results/validation/expert_pairs.csv",encoding="utf-8-sig") as f:
        ratings = list(csv.DictReader(f))
    if not ratings or any(r[k] not in LABELS for r in ratings for k in ("judge","human")):
        raise ValueError("Expected lowercase correct, missing, contradicted")
    for mode in (False,True):
        print("binary" if mode else "three labels", kappa(ratings,mode))
