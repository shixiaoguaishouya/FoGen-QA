#!/usr/bin/env python3
"""Aggregate validated judge records using question means, then question bootstrap."""
import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

BOOTSTRAP_SEED = 20261103
BOOTSTRAP_RESAMPLES = 10000
ROOT = Path(__file__).resolve().parents[2] / "work"
OUTPUT_FLAGS = ("substantive_answer", "explicit_refusal", "evidence_insufficiency_statement")
VALIDATION_FLAGS = ("span_unverified", "model_mismatch", "input_anomaly", "schema_repaired")


def read_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    rows = []
    lines = path.read_text(encoding="utf-8").splitlines()
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            # An interrupted append can leave one unfinished trailing record.
            if number == len(lines):
                continue
            raise ValueError(f"Malformed JSON in {path}:{number}") from None
        if not isinstance(row, dict):
            raise ValueError(f"Expected JSON object in {path}:{number}")
        rows.append(row)
    return rows


def load_results(path, units=None):
    """Last complete record wins; later failed or blocked calls cannot erase it."""
    results, errors = {}, {}
    for row in read_jsonl(path):
        key = row.get("unit_key")
        if not key:
            continue
        complete = row.get("status", "complete") == "complete" and isinstance(row.get("parsed_output"), dict)
        if complete and units is not None and key in units:
            from judge_runner import digest, parse_output
            unit = units[key]
            try:
                if row.get("evaluation_id") != unit["evaluation_id"]:
                    raise ValueError("result evaluation_id mismatch")
                if row.get("unit_sha256") and row["unit_sha256"] != digest(unit):
                    raise ValueError("result unit_sha256 mismatch")
                parse_output(json.dumps(row["parsed_output"]), unit)
            except (ValueError, TypeError, KeyError) as error:
                complete = False
                row = row | {"status": "error", "aggregation_error": str(error)}
        if complete:
            results[key] = row
            errors.pop(key, None)
        elif key not in results:
            errors[key] = row
    return results, errors


def derive_category(output, insufficiency_is_refusal=True):
    labels = [fact["label"] for fact in output["fact_labels"]]
    if "CONTRADICTED" in labels:
        return "INCORRECT"
    if labels and all(label == "CORRECT" for label in labels):
        return "FULLY_CORRECT"
    if "CORRECT" in labels:
        return "PARTIALLY_CORRECT"
    if (output["explicit_refusal"] or not output["substantive_answer"]
            or (insufficiency_is_refusal and output["evidence_insufficiency_statement"])):
        return "REFUSAL"
    return "INCORRECT"


def mean(values):
    return sum(values) / len(values) if values else None


def percentile(sorted_values, fraction):
    index = (len(sorted_values) - 1) * fraction
    lower = int(index)
    upper = min(lower + 1, len(sorted_values) - 1)
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * (index - lower)


def bootstrap_ci(values, resamples=BOOTSTRAP_RESAMPLES, seed=BOOTSTRAP_SEED):
    """Percentile CI from resampling question means with replacement."""
    if not values:
        return [None, None]
    if resamples < 1:
        raise ValueError("resamples must be positive")
    rng = random.Random(seed)
    n = len(values)
    estimates = sorted(sum(rng.choices(values, k=n)) / n for _ in range(resamples))
    return [percentile(estimates, .025), percentile(estimates, .975)]


def normalized_set(value):
    return {"G": "G400", "O": "O200", "GK": "GK100"}.get(value, value)


def group_key(unit):
    return unit["condition"], unit["gen"], normalized_set(unit["set"])


def question_means(rows, value):
    by_question = defaultdict(list)
    for row in rows:
        by_question[row["presentation_id"]].append(value(row))
    return [mean(items) for _, items in sorted(by_question.items())]


def write_csv(path, rows, fieldnames):
    with Path(path).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def output_path(path):
    path = Path(path).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError("Output directory must be inside " + str(ROOT))
    return path


def display(value):
    return "—" if value is None else f"{value:.4f}"


def aggregate_run(out_dir, insufficiency_is_refusal=True):
    out_dir = output_path(out_dir)
    units = read_jsonl(out_dir / "units.jsonl")
    if len({row["unit_key"] for row in units}) != len(units):
        raise ValueError("units.jsonl has duplicate unit keys")
    results, errors = load_results(out_dir / "results.jsonl", {unit["unit_key"]: unit for unit in units})
    unit_keys = {unit["unit_key"] for unit in units}
    orphan_result_keys = sorted((results.keys() | errors.keys()) - unit_keys)
    latest_stage = defaultdict(int)
    for unit in units:
        answer_key = (unit["condition"], unit["gen"], unit["run"], unit["presentation_id"])
        latest_stage[answer_key] = max(latest_stage[answer_key], int(unit.get("stage_used", unit["stage"])))
    per_unit, judged_groups, units_groups = [], defaultdict(list), defaultdict(list)
    for unit in units:
        key = unit["unit_key"]
        result = results.get(key)
        result_status = "complete" if result else "pending"
        if key in errors:
            result_status = "blocked" if errors[key].get("status") == "blocked" else "error"
        answer_key = (unit["condition"], unit["gen"], unit["run"], unit["presentation_id"])
        row = {field: unit.get(field) for field in (
            "unit_key", "evaluation_id", "condition", "gen", "run", "presentation_id", "base_id", "stage", "question_en", "answer_en")}
        row.update(set=normalized_set(unit["set"]), source_status=unit.get("status", "complete"),
                   result_status=result_status,
                   is_first=int(unit["stage"]) == 1,
                   is_final=int(unit["stage"]) == latest_stage[answer_key])
        units_groups[group_key(unit)].append(row)
        if result:
            output = result["parsed_output"]
            counts = Counter(fact["label"] for fact in output["fact_labels"])
            required = len(unit["facts"])
            if len(output["fact_labels"]) != required:
                raise ValueError(f"Fact count mismatch in result for {key}")
            row.update(category=derive_category(output, insufficiency_is_refusal),
                       label_source=result.get("label_source", "judge"),
                       correct=counts["CORRECT"], contradicted=counts["CONTRADICTED"],
                       missing=counts["MISSING"], required=required,
                       fcr=counts["CORRECT"] / required if required else None,
                       instructions_sha256=result.get("instructions_sha256", ""),
                       norm_version=result.get("norm_version", ""),
                       fact_labels=json.dumps(output["fact_labels"], ensure_ascii=False),
                       corrections_used=result.get("validation_flags", {}).get("corrections_used", 0),
                       input_total=result.get("input_total"),
                       usage=json.dumps(result.get("usage", {}), ensure_ascii=False))
            for flag in VALIDATION_FLAGS:
                row[flag] = bool(result.get("validation_flags", {}).get(flag, False))
            for flag in OUTPUT_FLAGS:
                row[flag] = output[flag]
            judged_groups[group_key(unit)].append(row)
        per_unit.append(row)

    source_path = out_dir / "coverage_sources.json"
    source_data = json.loads(source_path.read_text(encoding="utf-8")) if source_path.exists() else {}
    source_records = source_data.get("records", []) if isinstance(source_data, dict) else source_data
    source_groups, excluded = defaultdict(list), []
    for source in source_records:
        source_groups[group_key(source)].append(source)
        if source.get("status") != "complete":
            excluded.append(source)

    metric_groups, coverage_rows = [], []
    for key in sorted(units_groups.keys() | source_groups.keys()):
        condition, gen, question_set = key
        all_rows, rows, sources = units_groups[key], judged_groups[key], source_groups[key]
        first = [row for row in rows if row["is_first"]]
        final = [row for row in rows if row["is_final"]]
        final_fcr = question_means(final, lambda row: row["fcr"])
        first_refusal = mean(question_means(first, lambda row: row["category"] == "REFUSAL"))
        answered = [row for row in first if row["category"] != "REFUSAL"]
        metrics = dict(condition=condition, gen=gen, set=question_set,
                       final_answers=len(final), final_questions=len(final_fcr), first_answers=len(first),
                       first_questions=len({row["presentation_id"] for row in first}),
                       fcr=mean(final_fcr), fcr_ci95=bootstrap_ci(final_fcr),
                       first_refusal_rate=first_refusal,
                       first_coverage=None if first_refusal is None else 1 - first_refusal,
                       first_accuracy_among_answered=mean([row["category"] == "FULLY_CORRECT" for row in answered]),
                       first_non_refusal_answers=len(answered),
                       first_substantive_error_rate=mean(question_means(first, lambda row: row["contradicted"] > 0)))
        metrics["final_category_proportions"] = {
            category: mean(question_means(final, lambda row, category=category: row["category"] == category))
            for category in ("FULLY_CORRECT", "PARTIALLY_CORRECT", "INCORRECT", "REFUSAL")}
        metric_groups.append(metrics)
        excluded_sources = [source for source in sources if source.get("status") != "complete"]
        expected = sum(len(source.get("expected_stages", [1, 2] if source.get("stage_used") == 2 else [1])) for source in sources) if sources else len(all_rows)
        coverage = dict(condition=condition, gen=gen, set=question_set,
                        source_records=len(sources), incomplete_source_records=len(excluded_sources),
                        expected_units=expected, judgeable_units=len(all_rows),
                        excluded_units=expected - len(all_rows), judged=len(rows),
                        blocked=sum(row["result_status"] == "blocked" for row in all_rows),
                        errors=sum(row["result_status"] == "error" for row in all_rows),
                        pending=sum(row["result_status"] == "pending" for row in all_rows),
                        auto_refusal=sum(row["label_source"] == "rule_exact_idk" for row in rows))
        for flag in VALIDATION_FLAGS:
            coverage[flag] = sum(row.get(flag, False) for row in rows)
        coverage_rows.append(coverage)

    meta_path = out_dir / "run_meta.json"
    run_meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    auto_refusal_stages = run_meta.get("auto_refusal_stages")
    scope = ", ".join(map(str, auto_refusal_stages)) if auto_refusal_stages is not None else "unrecorded (legacy run)"
    report = dict(version="metrics_v1", insufficiency_is_refusal=insufficiency_is_refusal,
                  auto_refusal_stages=auto_refusal_stages,
                  bootstrap=dict(resamples=BOOTSTRAP_RESAMPLES, seed=BOOTSTRAP_SEED, method="question-level percentile"),
                  instructions_sha256=sorted({r.get("instructions_sha256", "") for r in results.values()}),
                  norm_versions=sorted({r.get("norm_version", "") for r in results.values()}),
                  run_meta=run_meta, groups=metric_groups, coverage=coverage_rows,
                  excluded_source_records=len(excluded), orphan_result_keys=orphan_result_keys)
    (out_dir / "metrics.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unit_fields = ["unit_key", "evaluation_id", "condition", "gen", "run", "presentation_id", "set", "base_id", "stage", "source_status", "result_status", "label_source", "is_first", "is_final", "category", "correct", "contradicted", "missing", "required", "fcr", *OUTPUT_FLAGS, *VALIDATION_FLAGS, "corrections_used", "instructions_sha256", "norm_version", "input_total", "usage", "question_en", "answer_en", "fact_labels"]
    write_csv(out_dir / "per_unit.csv", per_unit, unit_fields)
    coverage_fields = ["condition", "gen", "set", "source_records", "incomplete_source_records", "expected_units", "judgeable_units", "excluded_units", "judged", "blocked", "errors", "pending", "auto_refusal", *VALIDATION_FLAGS]
    write_csv(out_dir / "coverage.csv", coverage_rows, coverage_fields)
    write_csv(out_dir / "coverage_excluded.csv", excluded, ["condition", "gen", "run", "presentation_id", "set", "base_id", "status", "source_status", "stage_used", "expected_stages", "source_path", "reason"])
    lines = ["# Judge metrics", "", f"Insufficiency is refusal: **{str(insufficiency_is_refusal).lower()}**.", "",
             f"Automatic refusal rule: after norm_v1, remove `**` and `__`, strip whitespace and surrounding straight/curly double quotes, and match exactly `I do not know.`. Scope stages: **{scope}**. Completed rule-labelled results count in every metric and in Judged coverage; Auto refusal counts this subset.", "",
             "Instruction SHA-256: " + (", ".join(report["instructions_sha256"]) or str(run_meta.get("instructions_sha256", "unavailable"))) + ".",
             "Normalisation version: " + (", ".join(report["norm_versions"]) or str(run_meta.get("norm_version", "unavailable"))) + ".", "",
             "FCR and final category proportions use final answers. First-answer refusal, coverage and substantive-error rates average runs within each question, then average questions. Accuracy among answered pools first answers. Blocked, error and pending judgements are excluded from metric denominators and counted below; an unjudged final stage never falls back to stage 1.", "",
             f"FCR CI: question-level percentile bootstrap, {BOOTSTRAP_RESAMPLES:,} resamples, seed {BOOTSTRAP_SEED}. A single question gives a degenerate CI.", "",
             "| Condition | Generator | Set | Final answers / questions | FCR | 95% CI | Fully correct | Partially correct | Incorrect | Refusal |",
             "|---|---|---|---:|---:|---|---:|---:|---:|---:|"]
    for row in metric_groups:
        cats = row["final_category_proportions"]
        ci = " – ".join(display(value) for value in row["fcr_ci95"])
        lines.append(f"| {row['condition']} | {row['gen']} | {row['set']} | {row['final_answers']} / {row['final_questions']} | {display(row['fcr'])} | {ci} | " + " | ".join(display(cats[c]) for c in ("FULLY_CORRECT", "PARTIALLY_CORRECT", "INCORRECT", "REFUSAL")) + " |")
    lines += ["", "| Condition | Generator | Set | First answers / questions | Refusal rate | Coverage | Accuracy among answered | Non-refusal answers | Substantive-error rate |", "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in metric_groups:
        lines.append(f"| {row['condition']} | {row['gen']} | {row['set']} | {row['first_answers']} / {row['first_questions']} | {display(row['first_refusal_rate'])} | {display(row['first_coverage'])} | {display(row['first_accuracy_among_answered'])} | {row['first_non_refusal_answers']} | {display(row['first_substantive_error_rate'])} |")
    lines += ["", "## Coverage", "", "Expected units include incomplete source records. Judgeable units come from complete, structurally valid sources. Blocked and errors count units whose latest usable result has that status; pending units have no result. Schema repaired counts judged units where an exact echo of an allowed input fact field was removed before schema validation. Per-source exclusions and their reasons are in `coverage_excluded.csv`.", "", "| Condition | Generator | Set | Expected | Judgeable | Excluded | Judged | Blocked | Errors | Pending | Auto refusal | Span unverified | Model mismatch | Input anomaly | Schema repaired |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in coverage_rows:
        lines.append(f"| {row['condition']} | {row['gen']} | {row['set']} | " + " | ".join(str(row[name]) for name in ("expected_units", "judgeable_units", "excluded_units", "judged", "blocked", "errors", "pending", "auto_refusal", *VALIDATION_FLAGS)) + " |")
    if excluded:
        lines += ["", "| Condition | Generator | Set | Source status | Records |", "|---|---|---|---|---:|"]
        excluded_counts = Counter((*group_key(source), source.get("status", "unknown")) for source in excluded)
        for key, count in sorted(excluded_counts.items()):
            lines.append("| " + " | ".join(map(str, (*key, count))) + " |")
    if orphan_result_keys:
        lines += ["", f"Result keys absent from this unit manifest: {len(orphan_result_keys)} (listed in metrics.json and excluded from metrics)."]
    if len(report["instructions_sha256"]) > 1 or len(report["norm_versions"]) > 1:
        lines += ["", "This directory contains results from multiple instruction hashes or normalisation versions; inspect per_unit.csv before using pooled metrics."]
    (out_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--insufficiency-is-refusal", action=argparse.BooleanOptionalAction, default=True)
    args = parser.parse_args()
    result = aggregate_run(args.out_dir, args.insufficiency_is_refusal)
    print(json.dumps({"groups": len(result["groups"]), "judged": sum(row["judged"] for row in result["coverage"]), "report": str(args.out_dir / "REPORT.md")}))


if __name__ == "__main__":
    main()
