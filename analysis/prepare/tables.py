"""Rebuild analysis inputs into work/analysis, without touching frozen files."""
import csv, json, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/analysis"

def table(name):
    with (ROOT / name).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))

def items():
    for name in ("g400","gk100"):
        with (ROOT / "data/questions" / (name+".jsonl")).open(encoding="utf-8") as f:
            for line in f:
                yield json.loads(line)

def initialize():
    OUT.mkdir(parents=True,exist_ok=True)
    if not OUT.resolve().is_relative_to(ROOT / "work"):
        raise ValueError("Unexpected output directory")

GENS = ["gpt", "gemini", "deepseek", "qwen"]
