"""Prepare closed-book scoring units in work/. Read the bundled questions and scoring criteria."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random
import re


PROJECT = Path(__file__).resolve().parents[2]
HERE = PROJECT / "work"
DEFAULT_QUESTIONS = PROJECT / "data/inputs/open.jsonl"
DEFAULT_FACTS = PROJECT / "data/scoring/base_factset.jsonl"
DEFAULT_MAP = PROJECT / "data/scoring/presentation_fact_map.csv"
DEFAULT_CB = HERE / "main/runs/subjective"
NORM_VERSION = "norm_v1"
FACT_FIELDS = ("fact_id", "required_fact_en", "accepted_equivalents", "numeric_rule")
NUMERIC_CITATION = re.compile(r"\[\s*\d+(?:\s*[,\-–]\s*\d+)*\s*\]")
REFERENCE_HEADING = re.compile(
    r"^[ \t]*(?:#{1,6}[ \t]+References:?[ \t]*(?:#+[ \t]*)?"
    r"|\*\*References:?\*\*[ \t]*:?|References:?)[ \t]*\r?$",
    re.MULTILINE | re.IGNORECASE,
)
DATA_MARKER = re.compile(r"\[Data:[^\]]*\]")


def read_jsonl(path):
    rows = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_number}: expected an object")
            rows.append(row)
    return rows


def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def load_units(path):
    path = Path(path)
    return read_jsonl(path / "units.jsonl" if path.is_dir() else path)


def normalize_answer(answer):
    """Return (normalised answer, auditable rule counts); preserve all wording."""
    if not isinstance(answer, str):
        raise TypeError("answer must be a string")
    text = answer
    rules = []

    def record(rule, updated):
        nonlocal text
        removed = len(text) - len(updated)
        if removed:
            rules.append({"rule": rule, "removed_chars": removed})
        text = updated

    heading = REFERENCE_HEADING.search(text)
    if heading:
        record("lightrag_reference_section", text[:heading.start()])
    record("numeric_citations", NUMERIC_CITATION.sub("", text))
    record("graphrag_data_markers", DATA_MARKER.sub("", text))
    record("trailing_whitespace", text.rstrip())
    removed = len(answer) - len(text)
    fraction = removed / len(answer) if answer else 0.0
    return text, {
        "version": NORM_VERSION, "rules": rules, "removed_chars": removed,
        "removed_fraction": fraction, "over_half_removed": fraction > 0.5,
    }


def exact_idk(answer_en):
    """Match only protocol.is_refusal's exact branch on the norm_v1 answer."""
    return answer_en.replace("**", "").replace("__", "").strip().strip('\"“”') == "I do not know."


def parse_auto_refusal_stages(value):
    """Return the supported stage scope in its canonical order."""
    if isinstance(value, str):
        stages = tuple(part.strip() for part in value.split(","))
    else:
        stages = tuple(str(part) for part in value)
    if stages not in (("1",), ("1", "2")):
        raise ValueError("auto-refusal stages must be 1 or 1,2")
    return tuple(int(stage) for stage in stages)


def strip_source_doi(question):
    match = re.search(r"(?:\r?\n)[ \t]*Source DOI:[^\r\n]*(?:\r?\n)?\Z", question)
    return question[:match.start()].rstrip("\r\n") if match else question


def canonical_set(value):
    value = str(value).lower()
    return {"g": "G400", "g400": "G400", "o": "O200", "o200": "O200",
            "gk": "GK100", "gk100": "GK100"}.get(value, str(value))


def canonical_run(value):
    text = str(value)
    return text if text.startswith("run") else "run" + text


def load_question_facts(questions, facts, presentation_map):
    questions_by_id = {}
    for row in read_jsonl(questions):
        pid = row["id"]
        if pid in questions_by_id:
            raise ValueError(f"duplicate question: {pid}")
        questions_by_id[pid] = {**row, "set": canonical_set(row["set"]),
                                "question_en": strip_source_doi(row["question_en"])}
    facts_by_base = {}
    for row in read_jsonl(facts):
        base = row["base_id"]
        if base in facts_by_base:
            raise ValueError(f"duplicate fact base: {base}")
        selected = [{key: fact[key] for key in FACT_FIELDS} for fact in row["facts"]]
        if not selected or len({f["fact_id"] for f in selected}) != len(selected):
            raise ValueError(f"empty/duplicate facts: {base}")
        facts_by_base[base] = selected
    with Path(presentation_map).open(encoding="utf-8", newline="") as handle:
        mapping_rows = list(csv.DictReader(handle))
    mapping = {row["presentation_id"]: row["factset_base_id"] for row in mapping_rows}
    if len(mapping) != len(mapping_rows):
        raise ValueError("duplicate presentation IDs in presentation map")
    for pid in questions_by_id:
        if pid not in mapping or mapping[pid] not in facts_by_base:
            raise ValueError(f"missing question/fact mapping: {pid}")
    groups = {}
    for pid, question in questions_by_id.items():
        groups.setdefault(mapping[pid], {}).setdefault(question["set"], []).append(pid)
    differences = []
    pair_count = 0
    for base, sets in groups.items():
        for g in sets.get("G400", []):
            for o in sets.get("O200", []):
                pair_count += 1
                if questions_by_id[g]["question_en"] != questions_by_id[o]["question_en"]:
                    differences.append({"base_id": base, "g_id": g, "o_id": o,
                                        "g_text": questions_by_id[g]["question_en"],
                                        "o_text": questions_by_id[o]["question_en"]})
    return questions_by_id, facts_by_base, mapping, {
        "pairs_checked": pair_count, "differences": differences, "equal": not differences,
    }


def _last_per_id(path):
    rows = read_jsonl(path)
    latest = {}
    for row in rows:
        if not isinstance(row.get("id"), str) or not row["id"]:
            raise ValueError(f"source row missing id: {path}")
        latest[row["id"]] = row
    return latest, len(rows) - len(latest)


def closedbook_sources(root):
    """Yield (path, condition, generator, run) for each closed-book arm/run."""
    if root is None:
        return
    for path in sorted(Path(root).glob("*/run*/answers.jsonl")):
        yield path, "closedbook", path.parent.parent.name, canonical_run(path.parent.name)


def _assign_ids(units, out_dir, seed, reuse_private_map=None):
    """Preserve IDs across resume/rebuild and seed a permutation for new keys."""
    map_path = out_dir / "private_map.jsonl"
    map_paths = [map_path] if map_path.exists() else []
    if reuse_private_map is not None and Path(reuse_private_map).resolve() != map_path.resolve():
        map_paths.append(Path(reuse_private_map))
    by_key = {}
    by_id = {}
    for source in map_paths:
        source_keys, source_ids = set(), set()
        for row in read_jsonl(source):
            key, opaque = row["unit_key"], row["evaluation_id"]
            if (key in source_keys or opaque in source_ids
                    or not re.fullmatch(r"A04-\d{6}", opaque)):
                raise ValueError("private_map.jsonl contains duplicate/invalid mapping")
            if (key in by_key and by_key[key] != opaque
                    or opaque in by_id and by_id[opaque] != key):
                raise ValueError("private maps contain conflicting evaluation IDs")
            source_keys.add(key)
            source_ids.add(opaque)
            by_key[key] = opaque
            by_id[opaque] = key
    used = set(by_id)
    # Full permutation means incremental builds cannot reuse a previously assigned ID.
    numbers = list(range(1_000_000))
    random.Random(seed).shuffle(numbers)
    available = (f"A04-{number:06d}" for number in numbers)
    for unit in sorted(units, key=lambda row: row["unit_key"]):
        key = unit["unit_key"]
        if key not in by_key:
            opaque = next((candidate for candidate in available if candidate not in used), None)
            if opaque is None:
                raise ValueError("more than 1,000,000 evaluation IDs requested")
            by_key[key] = opaque
            used.add(opaque)
        unit["evaluation_id"] = by_key[key]
    # Keep historical mappings even when rebuilding a subset to prevent ID recycling.
    return [{"evaluation_id": opaque, "unit_key": key}
            for key, opaque in sorted(by_key.items())]


def build_units(out_dir, *, questions=DEFAULT_QUESTIONS, facts=DEFAULT_FACTS,
                presentation_map=DEFAULT_MAP, closedbook_root=DEFAULT_CB,
                seed=20261103,
                auto_refusal_stages="1,2", reuse_private_map=None):
    out_dir = Path(out_dir).resolve()
    if not out_dir.is_relative_to(HERE):
        raise ValueError("Output directory must be inside " + str(HERE))
    auto_refusal_stages = parse_auto_refusal_stages(auto_refusal_stages)
    questions_by_id, facts_by_base, mapping, equality = load_question_facts(
        questions, facts, presentation_map)
    sources = list(closedbook_sources(closedbook_root))
    if not sources:
        raise ValueError("no answer source files found")
    units, coverage, source_summaries = [], [], []
    seen_groups = set()
    for path, condition, gen, run in sources:
        group = condition, gen, run
        if group in seen_groups:
            raise ValueError(f"multiple source files for {group}; merge them explicitly first")
        seen_groups.add(group)
        latest, duplicates = _last_per_id(path)
        unknown = sorted(set(latest) - set(questions_by_id))
        if unknown:
            raise ValueError(f"unknown presentation IDs in {path}: {unknown[:5]}")
        source_summary = {"source_path": str(path), "condition": condition, "gen": gen,
                          "run": run, "unique_records": len(latest),
                          "duplicate_lines_superseded": duplicates,
                          "missing_presentations": len(questions_by_id) - len(latest),
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        source_summaries.append(source_summary)
        for pid, question in sorted(questions_by_id.items()):
            answer = latest.get(pid)
            raw_status = answer.get("status", "missing_status") if answer is not None else "missing"
            stage_used = answer.get("stage_used", 1) if answer is not None else 1
            valid_stage = type(stage_used) is int and stage_used in (1, 2)
            expected_stages = [1, 2] if stage_used == 2 else [1]
            row = {"condition": condition, "gen": gen, "run": run,
                   "presentation_id": pid, "set": question["set"], "base_id": mapping[pid],
                   "status": raw_status, "source_status": raw_status,
                   "stage_used": stage_used, "expected_stages": expected_stages,
                   "source_path": str(path)}
            stages = answer.get("stages", {}) if answer else {}
            if raw_status == "complete":
                if "[WITHHELD]" in json.dumps([question, facts_by_base[mapping[pid]], stages]):
                    raise ValueError(f"Restricted question, response or scoring text for {pid}")
                missing = [stage for stage in expected_stages if not isinstance(stages, dict)
                           or not isinstance(stages.get(str(stage)), dict)
                           or not isinstance(stages[str(stage)].get("text"), str)]
                if not valid_stage or missing:
                    row.update(status="invalid_structure", reason="invalid stage_used" if not valid_stage
                               else "missing stage text: " + ",".join(map(str, missing)))
                else:
                    final = stages[str(stage_used)]["text"]
                    row["final_answer_matches_stage"] = answer.get("final_answer") == final
                    for stage in expected_stages:
                        raw = stages[str(stage)]["text"]
                        normal, normalization = normalize_answer(raw)
                        units.append({"unit_key": "|".join((condition, gen, run, pid, str(stage))),
                                      "condition": condition, "gen": gen, "run": run,
                                      "presentation_id": pid, "set": question["set"],
                                      "base_id": mapping[pid], "stage": stage,
                                      "stage_used": stage_used, "status": "complete",
                                      "question_en": question["question_en"],
                                      "facts": facts_by_base[mapping[pid]], "answer_raw": raw,
                                      "answer_en": normal, "normalization": normalization,
                                      "auto_label": "exact_idk" if stage in auto_refusal_stages
                                      and exact_idk(normal) else None})
            coverage.append(row)
    if len({unit["unit_key"] for unit in units}) != len(units):
        raise ValueError("duplicate unit keys")
    out_dir.mkdir(parents=True, exist_ok=True)
    previous_meta = out_dir / "units_meta.json"
    if previous_meta.exists() and json.loads(previous_meta.read_text())["seed"] != seed:
        raise ValueError("cannot change evaluation ID seed in an existing output directory")
    private_map = _assign_ids(units, out_dir, seed, reuse_private_map)
    units.sort(key=lambda row: row["unit_key"])
    status_counts = {}
    for row in coverage:
        status_counts[row["status"]] = status_counts.get(row["status"], 0) + 1
    report = {"version": "coverage_v1", "records": coverage, "sources": source_summaries,
              "summary": {"source_files": len(sources), "answer_records": len(coverage),
                          "expected_units": sum(len(row["expected_stages"]) for row in coverage),
                          "complete_units": len(units), "record_status_counts": status_counts}}
    inputs = {"questions": questions, "facts": facts, "presentation_map": presentation_map}
    auto_counts = {}
    for unit in units:
        key = unit["gen"], unit["set"], unit["stage"]
        auto_counts[key] = auto_counts.get(key, 0) + (unit["auto_label"] == "exact_idk")
    meta = {"version": "units_v2", "norm_version": NORM_VERSION, "seed": seed,
            "units": len(units), "private_map_entries": len(private_map),
            "auto_refusal_rule": "exact_idk", "auto_refusal_stages": list(auto_refusal_stages),
            "auto_refusal_units": sum(auto_counts.values()),
            "auto_refusal_counts": [{"gen": gen, "set": group, "stage": stage, "units": count}
                                    for (gen, group, stage), count in sorted(auto_counts.items())],
            "reuse_private_map": ({"path": str(Path(reuse_private_map).resolve()),
                                  "sha256": hashlib.sha256(Path(reuse_private_map).read_bytes()).hexdigest()}
                                 if reuse_private_map is not None else None),
            "inputs": {name: {"path": str(path), "sha256": hashlib.sha256(Path(path).read_bytes()).hexdigest()}
                       for name, path in inputs.items()},
            "go_question_equality": equality,
            "normalization_over_half_removed": sum(u["normalization"]["over_half_removed"] for u in units),
            "adapters_reserved": []}
    write_jsonl(out_dir / "units.jsonl", units)
    write_jsonl(out_dir / "private_map.jsonl", private_map)
    (out_dir / "coverage_sources.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out_dir / "units_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return units


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--questions", type=Path, default=DEFAULT_QUESTIONS)
    parser.add_argument("--facts", type=Path, default=DEFAULT_FACTS)
    parser.add_argument("--presentation-map", type=Path, default=DEFAULT_MAP)
    parser.add_argument("--closedbook-root", type=Path, default=DEFAULT_CB)
    parser.add_argument("--seed", type=int, default=20261103)
    parser.add_argument("--auto-refusal-stages", type=parse_auto_refusal_stages, default=(1, 2),
                        metavar="1|1,2", help="exact I do not know. rule scope (default: 1,2)")
    parser.add_argument("--reuse-private-map", type=Path,
                        help="reuse evaluation IDs from an existing private_map.jsonl")
    args = parser.parse_args()
    units = build_units(args.out_dir, questions=args.questions, facts=args.facts,
                        presentation_map=args.presentation_map,
                        closedbook_root=args.closedbook_root,
                        seed=args.seed,
                        auto_refusal_stages=args.auto_refusal_stages,
                        reuse_private_map=args.reuse_private_map)
    meta = json.loads((args.out_dir / "units_meta.json").read_text())
    print(json.dumps({"units": len(units), "out_dir": str(args.out_dir),
                      "go_question_equality": meta["go_question_equality"],
                      "normalization_over_half_removed": meta["normalization_over_half_removed"],
                      "auto_refusal_stages": meta["auto_refusal_stages"],
                      "auto_refusal_units": meta["auto_refusal_units"],
                      "auto_refusal_counts": meta["auto_refusal_counts"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
