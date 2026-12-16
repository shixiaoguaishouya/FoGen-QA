#!/usr/bin/env python3
"""Offline scoring/reporting for objective answer runs."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[2]
ROOT = PROJECT / "work" / "main"


def _safe_root(root: Path) -> Path:
    root = root.resolve()
    if not any(root.is_relative_to(parent) for parent in (ROOT, PROJECT / "work/qwen_thinking")):
        raise ValueError("score root must be inside work/main or work/qwen_thinking")
    return root


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    good, bad = [], []
    if not path.exists():
        return good, []
    with path.open("r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError("JSON value is not an object")
                good.append(value)
            except Exception as exc:
                # Torn JSONL at EOF is expected after a killed process, but is reported.
                bad.append({"line": lineno, "error": str(exc)})
    return good, bad


def _mock_meta(meta: dict[str, Any]) -> bool:
    value = meta.get("mock")
    return bool(value) if isinstance(value, (bool, int)) else False


def _expected_count(meta: dict[str, Any], default: int) -> int:
    for key in ("expected_items", "selected_items", "item_count", "expected_count"):
        val = meta.get(key)
        if isinstance(val, int) and val >= 0:
            return val
    return default


def _load_keys(path: Path) -> dict[str, str]:
    with path.open(encoding="utf-8-sig",newline="") as handle:
        rows = list(csv.DictReader(handle))
    keys: dict[str, str] = {}
    for row in rows:
        qid, key = row.get("qid"), row.get("key")
        if not isinstance(qid, str) or key not in "ABCD":
            raise ValueError(f"invalid key record: {row!r}")
        if qid in keys:
            raise ValueError(f"duplicate qid in keys file: {qid}")
        keys[qid] = key
    return keys


def _record_id(row: dict[str, Any]) -> str | None:
    value = row.get("qid", row.get("id"))
    return value if isinstance(value, str) else None


def _score_records(rows: list[dict[str, Any]], keys: dict[str, str]) -> dict[str, Any]:
    chosen = {}
    for row in rows:
        row_id = _record_id(row)
        if not row_id:
            continue
        if row.get("status") == "complete" or row_id not in chosen:
            chosen[row_id] = row
    terminal = [r for r in chosen.values() if r.get("status") in {"complete", "error"}]
    complete = [r for r in terminal if r.get("status") == "complete"]
    correct = 0
    unknown = 0
    for row in terminal:
        qid = _record_id(row)
        choice = row.get("final_choice")
        if qid not in keys:
            unknown += 1
        elif row.get("status") == "complete" and isinstance(choice, str) and choice.strip().upper() == keys[qid]:
            correct += 1
    parse_fail = sum(bool(r.get("parse_failed")) for r in terminal)
    stage2 = sum(isinstance(r.get("stage_used"), (int, float)) and r.get("stage_used", 0) >= 2 for r in terminal)
    errors = sum(r.get("status") == "error" for r in terminal)
    denominator = len(terminal)
    return {
        "records": len(rows),
        "terminal": denominator,
        "complete": len(complete),
        "errors": errors,
        "correct": correct,
        "incorrect": denominator - correct,
        "unknown_qid": unknown,
        "accuracy": correct / denominator if denominator else None,
        "parse_fail": parse_fail,
        "parse_fail_rate": parse_fail / denominator if denominator else None,
        "stage2": stage2,
        "stage2_rate": stage2 / denominator if denominator else None,
        "resubmitted": sum(bool(r.get("resubmitted")) for r in terminal),
    }


def _discover(root: Path, set_name: str) -> list[tuple[Path, str, str, str]]:
    base = root / "runs" / set_name
    found = []
    if not base.exists():
        return found
    for run_dir in sorted(path for path in base.glob("*/run*") if path.is_dir()):
        arm = run_dir.parent.name
        run = run_dir.name
        found.append((run_dir, set_name, arm, run))
    return found


def score_objective(*, include_mock: bool = False, root: Path = ROOT, set_name: str = "objective") -> dict[str, Any]:
    """Score available objective runs and write CSV/JSON under ``scores``."""
    root = _safe_root(root)
    keys_path = PROJECT / "data/scoring/mcq_keys.csv"
    keys = _load_keys(keys_path)
    default_expected = len(keys)
    result_rows: list[dict[str, Any]] = []
    malformed: list[dict[str, Any]] = []
    combined: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for run_dir, set_name, arm, run in _discover(root, set_name):
        meta_path = run_dir / "run_meta.json"
        try:
            value = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
            meta = value if isinstance(value, dict) else {}
        except (OSError, ValueError):
            meta = {}
        if _mock_meta(meta) and not include_mock:
            continue
        rows, bad = _read_jsonl(run_dir / "answers.jsonl")
        for entry in bad:
            entry.update({"set": set_name, "arm": arm, "run": run})
        malformed.extend(bad)
        stats = _score_records(rows, keys)
        expected = _expected_count(meta, default_expected)
        stats.update({"set": set_name, "arm": arm, "run": run, "expected": expected,
                      "completion_rate": stats["terminal"] / expected if expected else None,
                      "complete_rate": stats["complete"] / expected if expected else None,
                      "mock": _mock_meta(meta)})
        result_rows.append(stats)
        combined[arm].append(stats)
    for arm, parts in sorted(combined.items()):
        sums = {k: sum((p.get(k) or 0) for p in parts) for k in ("records", "terminal", "complete", "errors", "correct", "incorrect", "parse_fail", "stage2", "resubmitted")}
        expected = sum(p["expected"] for p in parts)
        terminal = sums["terminal"]
        sums.update({"set": set_name, "arm": arm, "run": "combined", "expected": expected, "unknown_qid": sum(p["unknown_qid"] for p in parts),
                     "accuracy": sums["correct"] / terminal if terminal else None,
                     "parse_fail_rate": sums["parse_fail"] / terminal if terminal else None,
                     "stage2_rate": sums["stage2"] / terminal if terminal else None,
                     "completion_rate": terminal / expected if expected else None,
                     "complete_rate": sums["complete"] / expected if expected else None,
                     "mock": any(p["mock"] for p in parts)})
        result_rows.append(sums)
    result_rows.sort(key=lambda r: (r["arm"], 0 if r["run"] == "combined" else 1, str(r["run"])))
    report = {"schema": "answer_cb_v1_objective_scores", "set": set_name, "include_mock": include_mock,
              "keys": len(keys), "rows": result_rows, "malformed": malformed}
    score_dir = root / "scores"
    score_dir.mkdir(parents=True, exist_ok=True)
    (score_dir / "score_objective.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    fields = ["set", "arm", "run", "mock", "expected", "records", "terminal", "complete", "errors", "correct", "incorrect", "unknown_qid", "accuracy", "parse_fail", "parse_fail_rate", "stage2", "stage2_rate", "resubmitted", "completion_rate", "complete_rate"]
    with (score_dir / "score_objective.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows({k: row.get(k) for k in fields} for row in result_rows)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--include-mock", action="store_true")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--set", default="objective")
    args = parser.parse_args(argv)
    report = score_objective(include_mock=args.include_mock, root=args.root, set_name=args.set)
    for row in report["rows"]:
        print(f"{row['set']} {row['arm']} {row['run']}: terminal={row['terminal']}/{row['expected']} accuracy={row['accuracy']}")
    if report["malformed"]:
        print(f"malformed JSONL records: {len(report['malformed'])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
