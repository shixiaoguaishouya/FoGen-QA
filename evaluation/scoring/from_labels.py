"""Optional offline audit of derived scores from the structured, frozen labels."""
import csv
import json
from pathlib import Path
from aggregate import derive_category

base = Path(__file__).resolve().parents[2]
for path in sorted((base / "results").rglob("per_unit.csv")):
    n = 0
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            facts = json.loads(row["fact_labels"])
            flags = {k: row[k] == "True" for k in
                     ("explicit_refusal","substantive_answer","evidence_insufficiency_statement")}
            category = derive_category(dict(fact_labels=facts,**flags))
            fcr = sum(x["label"] == "CORRECT" for x in facts) / len(facts)
            if category != row["category"] or abs(fcr - float(row["fcr"])) > 1e-10:
                raise ValueError(f"Mismatch in {path.name}, record {n + 1}")
            n += 1
    print(path.relative_to(base),n)
