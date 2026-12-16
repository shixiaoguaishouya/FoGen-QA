#!/usr/bin/env python3
"""Independent answer judging, auditable retries, strict validation and resume."""
import argparse
import concurrent.futures
import copy
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import sys
import threading
import time
import unicodedata

import requests

from build_units import exact_idk, parse_auto_refusal_stages

BASE = Path(__file__).resolve().parents[2]
ROOT = BASE / "work"
MODEL = os.environ.get("FOGEN_JUDGE_MODEL", "claude-opus-5-5")
NORM_VERSION = "norm_v1"
DEFAULT_INSTRUCTIONS = BASE / "evaluation/prompts/judge/JUDGE_A_INSTRUCTIONS_v0.4_FROZEN_20261108.md"
FLAGS = ("substantive_answer", "explicit_refusal", "evidence_insufficiency_statement")
OUTPUT_KEYS = {"evaluation_id", "fact_labels", *FLAGS, "overall_reason"}
FACT_KEYS = {"fact_id", "label", "answer_span", "reason"}
ECHO_FIELDS = {"numeric_rule", "required_fact_en", "accepted_equivalents"}
LABELS = {"CORRECT", "CONTRADICTED", "MISSING"}
CITATIONS = re.compile(r"\[\s*\d+(?:\s*[,\-–]\s*\d+)*\s*\]")


def utcnow():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def initial_messages(unit, instructions):
    payload = {k: unit[k] for k in ("evaluation_id", "question_en", "facts", "answer_en")}
    return [{"role": "system", "content": instructions},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]


def is_blocked_reply(http_status, content, usage):
    tokens = usage.get("completion_tokens")
    return (http_status == 200 and isinstance(content, str) and not content.strip()
            and isinstance(tokens, (int, float)) and not isinstance(tokens, bool) and tokens <= 1)


class BlockedReply(RuntimeError):
    pass


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def normalize_span(text):
    text = re.sub(r"\*\*|__|`", "", text)
    text = CITATIONS.sub("", text)
    quotes = {"‘": "'", "’": "'", "“": '"', "”": '"'}
    text = "".join("-" if unicodedata.category(c) == "Pd" or c == "−"
                   else quotes.get(c, c) for c in text)
    return re.sub(r"\s+", " ", text).strip()


def parse_output(content, unit, validation_flags=None):
    if not isinstance(content, str):
        raise ValueError("assistant content must be a string")
    text = content.strip()
    if text.startswith("```"):
        match = re.fullmatch(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.S | re.I)
        if match:
            text = match.group(1)
    output = json.loads(text)
    if not isinstance(output, dict) or set(output) != OUTPUT_KEYS:
        raise ValueError("output must have exactly the six required fields")
    if output["evaluation_id"] != unit["evaluation_id"]:
        raise ValueError("evaluation_id mismatch")
    if any(type(output[f]) is not bool for f in FLAGS):
        raise ValueError("answer flags must be booleans")
    if not isinstance(output["overall_reason"], str) or not output["overall_reason"].strip():
        raise ValueError("overall_reason must be non-empty")
    facts = output["fact_labels"]
    if not isinstance(facts, list) or len(facts) != len(unit["facts"]):
        raise ValueError("fact_labels must include every input fact once")
    schema_repaired = False
    for row, fact in zip(facts, unit["facts"]):
        if isinstance(row, dict):
            extra = set(row) - FACT_KEYS
            if extra and extra <= ECHO_FIELDS and all(k in fact and row[k] == fact[k] for k in extra):
                for key in extra:
                    del row[key]
                schema_repaired = True
        if not isinstance(row, dict) or set(row) != FACT_KEYS:
            raise ValueError("fact label must have exactly four fields")
        if row["fact_id"] != fact["fact_id"]:
            raise ValueError("fact ids must match in input order")
        if not isinstance(row["label"], str) or row["label"] not in LABELS:
            raise ValueError("invalid fact label")
        if not isinstance(row["answer_span"], str):
            raise ValueError("answer_span must be a string")
        if not isinstance(row["reason"], str) or not row["reason"].strip():
            raise ValueError("fact reason must be non-empty")
        if row["label"] != "MISSING" and not row["answer_span"].strip():
            raise ValueError("correct/contradicted facts need a span")
    if any(r["label"] == "CONTRADICTED" for r in facts) and not output["substantive_answer"]:
        raise ValueError("contradiction requires substantive_answer=true")
    if schema_repaired and validation_flags is not None:
        validation_flags["schema_repaired"] = True
    return output


def span_failures(output, answer):
    normalized = normalize_span(answer)
    return [{"fact_id": row["fact_id"], "answer_span": row["answer_span"]}
            for row in output["fact_labels"]
            if row["answer_span"] and
            (not normalize_span(row["answer_span"]) or normalize_span(row["answer_span"]) not in normalized)]


def exact_idk_output(unit):
    output = {
        "evaluation_id": unit["evaluation_id"],
        "fact_labels": [{"fact_id": fact["fact_id"], "label": "MISSING", "answer_span": "",
                         "reason": "The answer is exactly 'I do not know.'"}
                        for fact in unit["facts"]],
        "substantive_answer": False, "explicit_refusal": True,
        "evidence_insufficiency_statement": False,
        "overall_reason": "Rule: the answer is exactly 'I do not know.'",
    }
    return parse_output(json.dumps(output), unit)


def same_decisions(left, right):
    return (all(left[f] == right[f] for f in FLAGS) and
            [(r["fact_id"], r["label"]) for r in left["fact_labels"]] ==
            [(r["fact_id"], r["label"]) for r in right["fact_labels"]])


def token_accounting(usage):
    """The relay exposes cache counts either directly or in prompt details."""
    details = usage.get("prompt_tokens_details", {})
    if not isinstance(details, dict):
        details = {}
    counts = {}
    for key in ("prompt_tokens", "cached_tokens", "cached_creation_tokens"):
        value = usage.get(key, details.get(key, 0) if key != "prompt_tokens" else 0)
        counts[key] = value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0
    return {**counts, "input_total": sum(counts.values())}


def read_jsonl(path, tolerate_partial=False):
    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                # A killed append can leave a partial line; completed records remain usable.
                if tolerate_partial:
                    continue
                raise ValueError("invalid JSONL in " + str(path)) from None
    return rows


class Audit:
    def __init__(self, out_dir, secret):
        self.out_dir, self.secret = out_dir, secret
        self.mutex = threading.Lock()

    def clean(self, obj):
        if isinstance(obj, str):
            return obj.replace(self.secret, "[REDACTED]")
        if isinstance(obj, dict):
            return {self.clean(k): self.clean(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [self.clean(v) for v in obj]
        return obj

    def append(self, name, record):
        data = json.dumps(self.clean(record), ensure_ascii=False) + "\n"
        with self.mutex:
            path = self.out_dir / name
            with path.open("ab+") as stream:
                stream.seek(0, os.SEEK_END)
                if stream.tell():
                    stream.seek(-1, os.SEEK_END)
                    if stream.read(1) != b"\n":
                        stream.write(b"\n")
                stream.write(data.encode())
                stream.flush()
                os.fsync(stream.fileno())

    def write(self, name, obj):
        (self.out_dir / name).write_text(json.dumps(self.clean(obj), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class Judge:
    def __init__(self, args, instructions, sha, config, audit):
        self.args, self.instructions, self.sha = args, instructions, sha
        self.config, self.audit = config, audit

    def request(self, unit, messages, kind, history):
        body = {"model": MODEL, "messages": messages, **self.args.extra_params}
        estimate = max(1, math.ceil(len(json.dumps(body, ensure_ascii=False).encode()) / 4))
        for retry in range(6):
            start, tick = utcnow(), time.monotonic()
            status, raw, error, content = None, None, None, None
            retryable = False
            try:
                response = requests.post(self.config["url"],
                                         json=body, headers={"Authorization": "Bearer " + self.config["key"]},
                                         timeout=600, allow_redirects=False)
                status = response.status_code
                try:
                    raw = response.json()
                except ValueError:
                    raw = {"unparsed_body": response.text}
                retryable = status == 429 or status >= 500
                if status != 200:
                    error = "HTTP " + str(status)
                elif isinstance(raw, dict):
                    try:
                        content = raw["choices"][0]["message"]["content"]
                    except (KeyError, IndexError, TypeError):
                        content = None
            except requests.RequestException as exc:
                retryable = True
                error = type(exc).__name__ + ": " + str(exc)
            usage = raw.get("usage", {}) if isinstance(raw, dict) else {}
            if not isinstance(usage, dict):
                usage = {}
            accounting = token_accounting(usage)
            input_total = accounting["input_total"]
            record = {"unit_key": unit["unit_key"], "evaluation_id": unit["evaluation_id"],
                      "attempt_kind": kind, "transport_attempt": retry + 1, "request_body": body,
                      "raw_response": raw, "usage": usage, "input_total": input_total,
                      "token_accounting": accounting,
                      "estimated_input_tokens": estimate, "input_anomaly": input_total > 1.5 * estimate,
                      "model_mismatch": status == 200 and (not isinstance(raw, dict) or raw.get("model") != MODEL),
                      "latency_seconds": time.monotonic() - tick, "started_at": start,
                      "finished_at": utcnow(), "http_status": status, "error": error,
                      "blocked": is_blocked_reply(status, content, usage)}
            self.audit.append("calls.jsonl", record)
            history.append(record)
            if not error:
                return content
            if not retryable or retry == 5:
                raise RuntimeError(error)
            time.sleep(self.args.retry_base_seconds * 2 ** retry)

    def judge(self, unit):
        start, tick, history = utcnow(), time.monotonic(), []
        result = {"evaluation_id": unit["evaluation_id"], "unit_key": unit["unit_key"],
                  "instructions_sha256": self.sha, "norm_version": NORM_VERSION,
                  "label_source": "rule_exact_idk" if unit.get("auto_label") == "exact_idk" else "judge",
                  "unit_sha256": digest(unit), "started_at": start,
                  "validation_flags": {"span_unverified": False, "model_mismatch": False,
                                       "input_anomaly": False, "schema_repaired": False,
                                       "corrections_used": 0},
                  "schema_retries": 0, "blocked_retries": 0}
        initial = initial_messages(unit, self.instructions)
        try:
            output = exact_idk_output(unit) if result["label_source"] == "rule_exact_idk" else None
            for attempt in range(0 if output is not None else 3):
                result["schema_retries"] = attempt
                content = self.request(unit, initial, "initial" if attempt == 0 else "schema_retry", history)
                if history[-1]["blocked"]:
                    if not result["blocked_retries"]:
                        result["blocked_retries"] = 1
                        content = self.request(unit, initial, "blocked_retry", history)
                    if history[-1]["blocked"]:
                        raise BlockedReply("empty assistant reply with completion_tokens <= 1 after one fresh retry")
                try:
                    output = parse_output(content, unit, result["validation_flags"])
                    break
                except (ValueError, TypeError) as exc:
                    result["schema_error"] = str(exc)
            if output is None:
                raise RuntimeError("schema validation failed after three fresh requests")
            result.pop("schema_error", None)
            original, conversation = copy.deepcopy(output), copy.deepcopy(initial)
            failed = span_failures(output, unit["answer_en"])
            for correction in range(2):
                if not failed:
                    break
                result["validation_flags"]["corrections_used"] += 1
                conversation.extend([
                    {"role": "assistant", "content": content},
                    {"role": "user", "content": "These answer spans are not verbatim substrings of answer_en: " +
                     json.dumps(failed, ensure_ascii=False) +
                     ". Return the full JSON again with verbatim contiguous spans. Keep ALL fact labels and all three boolean flags unchanged."}])
                try:
                    content = self.request(unit, conversation, "span_correction", history)
                    if history[-1]["blocked"]:
                        result["span_correction_error"] = "blocked span correction; original decisions retained"
                        output = original
                        break
                    corrected = parse_output(content, unit, result["validation_flags"])
                except (RuntimeError, ValueError, TypeError) as exc:
                    result["span_correction_error"] = str(exc)
                    continue
                if not same_decisions(original, corrected):
                    result["span_correction_error"] = "correction changed labels or flags; rejected"
                    output = original
                    break
                output = corrected
                failed = span_failures(output, unit["answer_en"])
            result["validation_flags"]["span_unverified"] = bool(span_failures(output, unit["answer_en"]))
            result["span_failures"] = span_failures(output, unit["answer_en"])
            result.update(status="complete", parsed_output=output)
        except BlockedReply as exc:
            result.update(status="blocked", blocked_reason=str(exc))
        except Exception as exc:
            result.update(status="error", error=type(exc).__name__ + ": " + str(exc))
        result["validation_flags"]["model_mismatch"] = any(c["model_mismatch"] for c in history)
        result["validation_flags"]["input_anomaly"] = any(c["input_anomaly"] for c in history)
        last = history[-1] if history else {}
        result.update(usage=last.get("usage", {}), input_total=last.get("input_total", 0),
                      token_accounting=last.get("token_accounting", {}),
                      estimated_input_tokens=last.get("estimated_input_tokens", 0),
                      usage_by_call=[c["usage"] for c in history], request_count=len(history),
                      latency_seconds=time.monotonic() - tick, finished_at=utcnow())
        self.audit.append("results.jsonl", result)
        return result


def run(args):
    out_dir = args.out_dir.resolve()
    if not out_dir.is_relative_to(ROOT):
        raise ValueError("--out-dir must be inside " + str(ROOT))
    instructions_bytes = args.instructions.read_bytes()
    sha = hashlib.sha256(instructions_bytes).hexdigest()
    if args.expect_instructions_sha and sha != args.expect_instructions_sha:
        raise ValueError("instruction SHA-256 differs from --expect-instructions-sha")
    instructions = instructions_bytes.decode("utf-8")
    if not isinstance(args.extra_params, dict) or {"model", "messages"} & set(args.extra_params):
        raise ValueError("--extra-params must be an object and cannot replace model or messages")
    from urllib.parse import urlsplit
    if not args.online:
        raise ValueError("Explicit --online is required to send units for judging.")
    config = {"url": os.environ.get("FOGEN_JUDGE_URL",""), "key": os.environ.get("FOGEN_JUDGE_KEY","")}
    url = urlsplit(config["url"])
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.query or url.fragment or not config["key"]:
        raise ValueError("Set FOGEN_JUDGE_URL (HTTPS) and FOGEN_JUDGE_KEY.")
    source_units = read_jsonl(args.units)
    if not source_units:
        raise ValueError("no units found")
    if args.unit_keys and args.units.resolve() == (out_dir / "units.jsonl").resolve():
        raise ValueError("--unit-keys requires an input manifest outside the output directory")
    units = source_units
    if args.unit_keys:
        wanted = set(args.unit_keys.read_text().splitlines()) - {""}
        units = [u for u in units if u["unit_key"] in wanted]
        if {u["unit_key"] for u in units} != wanted:
            raise ValueError("unit-key list contains unknown keys")
    if len({u["unit_key"] for u in units}) != len(units) or len({u["evaluation_id"] for u in units}) != len(units):
        raise ValueError("duplicate unit keys or evaluation ids")
    if any(u.get("status") != "complete" for u in units):
        raise ValueError("units file must only contain complete answer records")
    units_meta_path = args.units.parent / "units_meta.json"
    if not units_meta_path.exists():
        units_meta_path = args.units.parent / "run_meta.json"
    units_meta = json.loads(units_meta_path.read_text()) if units_meta_path.exists() else {}
    auto_refusal_stages = list(parse_auto_refusal_stages(units_meta.get("auto_refusal_stages", [1])))
    for unit in units:
        auto_label = unit.get("auto_label")
        if auto_label is not None and (auto_label != "exact_idk"
                or unit["stage"] not in auto_refusal_stages or not exact_idk(unit["answer_en"])):
            raise ValueError("invalid or out-of-scope auto_label")
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / ".runner.lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("another runner holds the output directory lock") from None
        audit = Audit(out_dir, config["key"])
        meta_path = out_dir / "run_meta.json"
        identity = {"instructions_sha256": sha, "norm_version": NORM_VERSION, "model": MODEL,
                    "auto_refusal_rule": "exact_idk", "auto_refusal_stages": auto_refusal_stages,
                    "extra_params": args.extra_params, "units_sha256": digest(sorted(units, key=lambda u: u["unit_key"]))}
        if meta_path.exists():
            old_meta = json.loads(meta_path.read_text())
            legacy_defaults = {"auto_refusal_rule": "exact_idk", "auto_refusal_stages": [1]}
            if any(old_meta.get(k, legacy_defaults.get(k)) != v for k, v in identity.items()):
                raise ValueError("run identity changed; use a separate --out-dir")
        audit.write("run_meta.json", {**identity, "workers": args.workers, "timeout_seconds": 600,
                    "order_seed": args.order_seed, "request_order_seed": args.order_seed,
                    "retry_base_seconds": args.retry_base_seconds,
                    "retry_blocked": args.retry_blocked,
                    "input_estimate": "ceil(UTF-8 JSON request body bytes / 4); anomaly if input_total > 1.5 * estimate",
                    "source_units": str(args.units.resolve()), "updated_at": utcnow()})
        if args.units.resolve() != out_dir / "units.jsonl":
            (out_dir / "units.jsonl").write_text("".join(json.dumps(audit.clean(u), ensure_ascii=False) + "\n" for u in units), encoding="utf-8")
        audit.write("private_map.json", {u["evaluation_id"]: u["unit_key"] for u in units})
        coverage_source = args.units.parent / "coverage_sources.json"
        if coverage_source.exists() and not args.unit_keys and coverage_source.resolve() != out_dir / "coverage_sources.json":
            audit.write("coverage_sources.json", json.loads(coverage_source.read_text()))
        unit_by_key = {u["unit_key"]: u for u in units}
        existing = {}
        for result in read_jsonl(out_dir / "results.jsonl", tolerate_partial=True):
            unit = unit_by_key.get(result.get("unit_key"))
            if not (unit and result.get("instructions_sha256") == sha and result.get("norm_version") == NORM_VERSION and result.get("unit_sha256") == digest(unit)):
                continue
            if result.get("status") == "blocked":
                if not args.retry_blocked:
                    existing[unit["unit_key"]] = result
                elif existing.get(unit["unit_key"], {}).get("status") == "blocked":
                    existing.pop(unit["unit_key"])
            elif result.get("status") == "complete":
                try:
                    parse_output(json.dumps(result.get("parsed_output")), unit)
                    existing[unit["unit_key"]] = result
                except (ValueError, TypeError):
                    pass
        pending = [u for u in units if u["unit_key"] not in existing]
        random.Random(args.order_seed).shuffle(pending)
        if pending or not (out_dir / "request_order.json").exists():
            audit.write("request_order.json", [u["evaluation_id"] for u in pending])
        judge = Judge(args, instructions, sha, config, audit)
        errors, blocked = 0, 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(judge.judge, u) for u in pending]
            for future in concurrent.futures.as_completed(futures):
                result = future.result()
                errors += result["status"] == "error"
                blocked += result["status"] == "blocked"
                print(json.dumps({"evaluation_id": result["evaluation_id"], "status": result["status"],
                                  "validation_flags": result["validation_flags"]}), flush=True)
        summary = {"selected_units": len(units), "resume_skipped": len(existing),
                   "new_complete": len(pending) - errors - blocked, "new_blocked": blocked, "new_errors": errors,
                   "instructions_sha256": sha, "norm_version": NORM_VERSION}
        audit.write("runner_summary.json", summary)
        print(json.dumps(summary), flush=True)
        return 1 if errors else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--units", type=Path, required=True, help="units.jsonl produced by build_units.py")
    parser.add_argument("--out-dir", type=Path, required=True, help="one directory per independent judge run")
    parser.add_argument("--unit-keys", type=Path, help="optional newline-delimited unit-key selection")
    parser.add_argument("--online", action="store_true")
    parser.add_argument("--instructions", type=Path, default=DEFAULT_INSTRUCTIONS)
    parser.add_argument("--expect-instructions-sha", help="refuse if instructions do not match this SHA-256")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--extra-params", type=json.loads, default={}, help="additional request-body JSON fields")
    parser.add_argument("--order-seed", type=int, default=20261103)
    parser.add_argument("--retry-base-seconds", type=float, default=1.0, help="transport retry exponential-backoff base")
    parser.add_argument("--retry-blocked", action="store_true", help="resend blocked units on resume")
    args = parser.parse_args()
    if args.workers < 1 or args.retry_base_seconds < 0:
        parser.error("workers must be positive and retry base nonnegative")
    try:
        return run(args)
    except (ValueError, OSError) as exc:
        # Do not echo exception details from config parsing or file contents.
        print("Runner setup failed: " + (str(exc) if isinstance(exc, ValueError) and not isinstance(exc, json.JSONDecodeError) else type(exc).__name__), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
