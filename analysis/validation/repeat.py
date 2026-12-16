"""Agreement for paired repeat ratings, one pair per fact instance."""
import csv,json
from pathlib import Path
from collections import Counter
LABELS = ("CORRECT", "CONTRADICTED", "MISSING")


def label_agreement(pairs):
    if not pairs:
        return dict(n=0, agreement=None, kappa=None, confusion={a: {b: 0 for b in LABELS} for a in LABELS})
    n = len(pairs)
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    observed = sum(a == b for a, b in pairs) / n
    expected = sum(left[label] * right[label] for label in LABELS) / n ** 2
    # Kappa is undefined when both raters assign one category to every item.
    kappa = (observed - expected) / (1 - expected) if expected < 1 else None
    counts = Counter(pairs)
    return dict(n=n, agreement=observed, kappa=kappa,
                confusion={a: {b: counts[a, b] for b in LABELS} for a in LABELS})



if __name__ == "__main__":
    path = Path(__file__).resolve().parents[2] / "results/validation/repeat_fact_pairs.csv"
    with path.open(encoding="utf-8") as f:
        pairs = [(r["label_A"],r["label_B"]) for r in csv.DictReader(f)]
    print(json.dumps(label_agreement(pairs),indent=2))
