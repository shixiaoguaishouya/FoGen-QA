#!/usr/bin/env python3
"""Closed-book answering runner (the only module that can contact a provider)."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import signal
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import requests

import common
import protocol

MODEL = {
    "gpt": "gpt-6.1-sol",
    "gemini": "gemini-3.8-flash",
    "deepseek": "deepseek-flash",
    "qwen": "Qwen/Qwen3.8-27B",
    "qwen_think": "Qwen/Qwen3.8-27B",
}
@dataclass
class TransportResult:
    status: int | None
    raw_response: Any
    error_kind: str | None = None
    error_text: str | None = None


class HTTPTransport:
    def __init__(self, arm, relay, qwen_base_url, timeout, secrets, endpoint, key):
        self.arm, self.relay, self.timeout = arm, relay, timeout
        self.secrets = [x for x in secrets if x]
        self.endpoint, self.key = endpoint, key
        self.session_local = threading.local()
        self.qwen_base_url = qwen_base_url

    def send(self, body, context):
        if not hasattr(self.session_local, "session"):
            self.session_local.session = requests.Session()
            self.session_local.session.trust_env = False
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = "Bearer " + self.key
        try:
            response = self.session_local.session.post(
                self.endpoint, json=body, headers=headers, timeout=self.timeout,
                allow_redirects=False,
            )
            try:
                payload = response.json()
            except ValueError:
                payload = response.text
            if response.status_code >= 500 or response.status_code == 429:
                kind = "http_%s" % response.status_code
            elif response.status_code >= 400:
                kind = "http_%s" % response.status_code
            elif not isinstance(payload, dict) or not _valid_chat_payload(payload):
                kind = "bad_payload"
            else:
                kind = None
            return TransportResult(response.status_code, payload, kind,
                                   response.text if response.status_code >= 400 else None)
        except requests.Timeout as exc:
            return TransportResult(None, {}, "timeout", str(exc))
        except requests.ConnectionError as exc:
            return TransportResult(None, {}, "connection", str(exc))
        except requests.RequestException as exc:
            return TransportResult(None, {}, "request", str(exc))


def _clean_secret(value, secrets):
    if not isinstance(value, str):
        return value
    for secret in secrets:
        if secret:
            value = value.replace(secret, "[REDACTED]")
    # Never retain a header-shaped credential accidentally returned by a relay.
    value = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._~+/=-]+", r"\1[REDACTED]", value)
    return value


def _sanitize(value, secrets):
    if isinstance(value, dict):
        return {str(k): _sanitize(v, secrets) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize(v, secrets) for v in value]
    return _clean_secret(value, secrets)


def _response_content(payload):
    try:
        choice = payload.get("choices", [])[0]
        message = choice.get("message", {})
        content = message.get("content", "")
        reasoning_content = message.get("reasoning_content")
        if isinstance(content, list):
            content = "".join(part.get("text", "") if isinstance(part, dict) else str(part)
                                for part in content)
        return (str(content or ""), choice.get("finish_reason"), payload.get("model"),
                payload.get("usage", {}), reasoning_content)
    except (AttributeError, IndexError, TypeError):
        return "", None, None, {}, None


def _valid_chat_payload(payload):
    try:
        choice = payload["choices"][0]
        return isinstance(choice, dict) and isinstance(choice["message"], dict)
    except (KeyError, IndexError, TypeError):
        return False


def _transport_failed(result):
    return (result.status is None or result.status >= 400
            or result.error_kind == "bad_payload")


def _retryable(result):
    return (result.error_kind in {"timeout", "connection", "request", "transport", "bad_payload", "http_429"}
            or (isinstance(result.status, int) and 500 <= result.status < 600))


def _usage_int(usage, key, default=None):
    if not isinstance(usage, dict) or key not in usage or usage.get(key) is None:
        return default
    try:
        return int(usage.get(key))
    except (TypeError, ValueError):
        return default


def _reasoning_tokens(usage):
    if not isinstance(usage, dict):
        return None
    details = usage.get("completion_tokens_details")
    if isinstance(details, dict) and details.get("reasoning_tokens") is not None:
        return _usage_int(details, "reasoning_tokens")
    return _usage_int(usage, "reasoning_tokens")


def _message_characters(messages):
    return sum(len(str(message.get("content", "")))
               for message in messages if isinstance(message, dict))


def _stage1_expected_max(messages):
    return int(math.ceil(_message_characters(messages) / 2.5) + 120)


def _stage2_expected_max(stage1_usage):
    prompt = _usage_int(stage1_usage, "prompt_tokens")
    completion = _usage_int(stage1_usage, "completion_tokens")
    reasoning = _reasoning_tokens(stage1_usage)
    if prompt is None or completion is None:
        return None
    # The relay occasionally omits reasoning_tokens.  The rule treats that as
    # zero; reasoning is recorded, but never used as a classification signal.
    return int(prompt + completion - (reasoning or 0) + 120)


def _classify_route(arm, usage, expected_max_prompt_tokens):
    """Classify GPT relay calls; non-GPT arms remain route-unknown."""
    if arm != "gpt" or expected_max_prompt_tokens is None:
        return "unknown"
    prompt_tokens = _usage_int(usage, "prompt_tokens")
    if prompt_tokens is None:
        return "unknown"
    return "prefix" if prompt_tokens > expected_max_prompt_tokens else "clean"


def _route_control_enabled(args):
    value = getattr(args, "route_control", None)
    if value is None:
        return False
    return value == "on"


class Output:
    def __init__(self, path, secrets):
        self.path = common.writable_path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        self.secrets = secrets
        self.lock = threading.Lock()

    def append(self, name, row):
        if name != "answers.jsonl":
            return
        line = json.dumps(_sanitize(row, self.secrets), ensure_ascii=False, separators=(",", ":")) + "\n"
        with self.lock:
            with (self.path / name).open("a", encoding="utf-8") as handle:
                handle.write(line)
                handle.flush()
                os.fsync(handle.fileno())


def _call(transport, body, context, output, max_retries):
    """Transport retries are distinct from protocol retries and call logs are omitted."""
    for transport_attempt in range(1, max_retries + 2):
        started = time.monotonic()
        try:
            result = transport.send(body, {**context, "transport_attempt": transport_attempt})
        except Exception as exc:
            result = TransportResult(None, {}, "transport", str(exc))
        elapsed = time.monotonic() - started
        payload = result.raw_response if isinstance(result.raw_response, (dict, list)) else result.raw_response
        if (isinstance(result.status, int) and result.status < 400
                and not _valid_chat_payload(payload)):
            result.error_kind = "bad_payload"
        content, finish_reason, returned_model, usage, reasoning_content = _response_content(
            payload if isinstance(payload, dict) else {})
        expected_max = context.get("expected_max_prompt_tokens")
        prompt_tokens = _usage_int(usage, "prompt_tokens")
        completion_tokens = _usage_int(usage, "completion_tokens")
        reasoning_tokens = _reasoning_tokens(usage)
        route = _classify_route(context.get("route_arm"), usage, expected_max)
        call_id = uuid.uuid4().hex
        output.append("calls.jsonl", {
            "call_id": call_id, "item_id": context["item_id"], "request": body,
            "response": payload, "http_status": result.status, "returned_model": returned_model,
            "usage": usage, "reasoning_content": reasoning_content, "finish_reason": finish_reason,
            "latency_seconds": elapsed,
            "timestamp_utc": common.utc_now(), "stage": context["stage"],
            "attempt": context["attempt"], "transport_attempt": transport_attempt,
            "submission": context.get("submission", 1),
            "error_kind": result.error_kind, "error": result.error_text,
            "route": route, "expected_max_prompt_tokens": expected_max,
            "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
            "reasoning_tokens": reasoning_tokens,
        })
        if not _retryable(result) or transport_attempt > max_retries:
            return call_id, content, finish_reason, result, {
                "route": route, "expected_max_prompt_tokens": expected_max,
                "prompt_tokens": prompt_tokens, "reasoning_tokens": reasoning_tokens,
                "usage": usage,
            }
        time.sleep(min(30.0, 0.5 * (2 ** (transport_attempt - 1))))
    raise AssertionError("unreachable")


def _route_call(transport, body, context, output, max_retries, *, route_control,
                route_attempts, expected_max_prompt_tokens):
    """Send one request, re-asking prefix-routed GPT calls with the same body."""
    calls = []
    route_unknown = False
    for route_attempt in range(1, route_attempts + 1):
        call_id, reply, finish, result, route_meta = _call(
            transport, body,
            {**context, "route_arm": context.get("model_arm", context.get("arm")),
             "expected_max_prompt_tokens": expected_max_prompt_tokens,
             "route_attempt": route_attempt},
            output, max_retries)
        calls.append(call_id)
        route = route_meta.get("route")
        route_unknown = route_unknown or route == "unknown"
        if _transport_failed(result):
            return {"call_ids": calls, "call_id": call_id, "reply": reply,
                    "finish": finish, "result": result, "meta": route_meta,
                    "route_failed": False, "route_unknown": route_unknown}
        if route_control and route == "prefix":
            if route_attempt < route_attempts:
                # Relay route selection is independent of transport retries.
                time.sleep(2.0 + random.uniform(0.0, 0.5))
                continue
            return {"call_ids": calls, "call_id": None, "reply": "", "finish": None,
                    "result": result, "meta": route_meta, "route_failed": True,
                    "route_unknown": route_unknown}
        return {"call_ids": calls, "call_id": call_id, "reply": reply,
                "finish": finish, "result": result, "meta": route_meta,
                "route_failed": False, "route_unknown": route_unknown}
    raise AssertionError("unreachable")


def _protocol_request(transport, body, context, output, max_retries, *, route_control=False,
                      route_attempts=1, expected_max_prompt_tokens=None):
    """Send one protocol request, repeating the identical body once on truncation."""
    attempts, calls = [], []
    route_unknown = False
    selected_usage = None
    for attempt in (1, 2):
        routed = _route_call(
            transport, body, {**context, "attempt": attempt}, output, max_retries,
            route_control=route_control, route_attempts=route_attempts,
            expected_max_prompt_tokens=expected_max_prompt_tokens)
        calls.extend(routed["call_ids"])
        route_unknown = route_unknown or routed["route_unknown"]
        if routed["route_failed"]:
            return calls, attempts, "", None, routed["result"], {
                "route_failed": True, "route_unknown": route_unknown,
                "usage": None,
            }
        call_id = routed["call_id"]
        reply, finish, result = routed["reply"], routed["finish"], routed["result"]
        selected_usage = routed["meta"].get("usage") or {}
        attempts.append({"text": reply, "finish_reason": finish, "call_id": call_id,
                         "attempt": attempt})
        if _transport_failed(result):
            break
        if attempt == 1 and (finish == "length" or not reply):
            continue
        break
    return calls, attempts, attempts[-1]["text"], attempts[-1]["finish_reason"], result, {
        "route_failed": False, "route_unknown": route_unknown, "usage": selected_usage,
    }


def _answer_once(item, args, transport, output, prompts, submission):
    item_id = item.get("qid") if args.set_name == "objective" else item.get("id")
    messages = protocol.first_messages(item, args.set_name, prompts)
    call_ids, stages = [], {}
    route_control = _route_control_enabled(args)
    route_attempts = getattr(args, "route_attempts", 4)
    stage1_expected = _stage1_expected_max(messages)
    body = {"model": MODEL[args.arm], "messages": messages}
    calls1, attempts1, reply, finish, result, route1 = _protocol_request(
        transport, body,
        {"item_id": item_id, "set": args.set_name, "stage": 1,
         "model": MODEL[args.arm], "model_arm": args.arm, "submission": submission},
        output, args.transport_retries, route_control=route_control,
        route_attempts=route_attempts, expected_max_prompt_tokens=stage1_expected)
    call_ids.extend(calls1)
    if route1["route_failed"]:
        return {"id": item_id, "qid": item.get("qid"), "set": args.set_name,
                "arm": args.arm, "run": args.run, "status": "error",
                "error": "route_prefix", "stage_used": 1, "refusal": False,
                "parse_failed": False, "call_ids": call_ids, "stages": stages,
                "submission": submission, "route_unknown": route1["route_unknown"]}
    stages["1"] = {"text": reply, "finish_reason": finish,
                    "call_id": attempts1[-1]["call_id"],
                    "attempt": attempts1[-1]["attempt"], "attempts": attempts1}
    if _transport_failed(result):
        return {"id": item_id, "qid": item.get("qid"), "set": args.set_name,
                "arm": args.arm, "run": args.run, "status": "error",
                "error": result.error_kind or "transport_error", "final_choice": None,
                "final_answer": "", "stage_used": 1, "refusal": False,
                "parse_failed": False, "call_ids": call_ids, "stages": stages,
                "submission": submission, "route_unknown": route1["route_unknown"]}
    route_unknown = route1["route_unknown"]
    stage = 1
    if args.set_name == "objective":
        choice = protocol.parse_choice(reply)
        parse_failed = choice is None
        refusal = False
        if parse_failed:
            stage = 2
            messages = protocol.followup_messages(messages, reply, args.set_name, prompts)
            body = {"model": MODEL[args.arm], "messages": messages}
            stage2_expected = _stage2_expected_max(route1.get("usage"))
            ids2, attempts2, reply2, finish2, result, route2 = _protocol_request(
                transport, body,
                {"item_id": item_id, "set": args.set_name, "stage": stage,
                 "model": MODEL[args.arm], "model_arm": args.arm,
                 "submission": submission}, output, args.transport_retries,
                route_control=route_control, route_attempts=route_attempts,
                expected_max_prompt_tokens=stage2_expected)
            call_ids.extend(ids2)
            route_unknown = route_unknown or route2["route_unknown"]
            if route2["route_failed"]:
                return {"id": item_id, "qid": item.get("qid"), "set": args.set_name,
                        "arm": args.arm, "run": args.run, "status": "error",
                        "error": "route_prefix", "stage_used": stage,
                        "refusal": False, "parse_failed": False,
                        "call_ids": call_ids, "stages": stages,
                        "submission": submission, "route_unknown": route_unknown}
            stages[str(stage)] = {"text": reply2, "finish_reason": finish2,
                                  "call_id": ids2[-1], "attempt": attempts2[-1]["attempt"],
                                  "attempts": attempts2}
            if _transport_failed(result):
                return {"id": item_id, "qid": item.get("qid"), "set": args.set_name,
                        "arm": args.arm, "run": args.run, "status": "error",
                        "error": result.error_kind or "transport_error", "final_choice": None,
                        "final_answer": "", "stage_used": stage, "refusal": False,
                        "parse_failed": False, "call_ids": call_ids, "stages": stages,
                        "submission": submission, "route_unknown": route_unknown}
            reply, finish = reply2, finish2
            choice = protocol.parse_choice(reply)
            parse_failed = choice is None
        return {"id": item_id, "qid": item.get("qid"), "set": args.set_name,
                "arm": args.arm, "run": args.run, "status": "complete",
                "final_choice": choice, "final_answer": reply, "stage_used": stage,
                "refusal": refusal, "parse_failed": parse_failed, "call_ids": call_ids,
                "stages": stages, "submission": submission, "route_unknown": route_unknown}
    service_refusal_stages = []
    if len(reply.split()) <= 150 and protocol.is_service_refusal(reply):
        service_refusal_stages.append(1)
    refusal = protocol.is_refusal(reply) if not service_refusal_stages else False
    stage_used = 1
    if refusal:
        stage = 2
        messages = protocol.followup_messages(messages, reply, args.set_name, prompts)
        body = {"model": MODEL[args.arm], "messages": messages}
        stage2_expected = _stage2_expected_max(route1.get("usage"))
        ids2, attempts2, reply2, finish2, result, route2 = _protocol_request(
            transport, body,
            {"item_id": item_id, "set": args.set_name, "stage": stage,
             "model": MODEL[args.arm], "model_arm": args.arm,
             "submission": submission}, output, args.transport_retries,
            route_control=route_control, route_attempts=route_attempts,
            expected_max_prompt_tokens=stage2_expected)
        call_ids.extend(ids2)
        route_unknown = route_unknown or route2["route_unknown"]
        if route2["route_failed"]:
            return {"id": item_id, "set": args.set_name, "arm": args.arm, "run": args.run,
                    "status": "error", "error": "route_prefix", "stage_used": stage,
                    "refusal": False, "parse_failed": False, "call_ids": call_ids,
                    "stages": stages, "submission": submission,
                    "route_unknown": route_unknown}
        stages[str(stage)] = {"text": reply2, "finish_reason": finish2, "call_id": ids2[-1],
                              "attempt": attempts2[-1]["attempt"], "attempts": attempts2}
        if _transport_failed(result):
            return {"id": item_id, "set": args.set_name, "arm": args.arm, "run": args.run,
                    "status": "error", "error": result.error_kind or "transport_error",
                    "final_choice": None, "final_answer": "", "stage_used": stage,
                    "refusal": True, "parse_failed": False, "call_ids": call_ids,
                    "stages": stages, "submission": submission,
                    "route_unknown": route_unknown}
        reply, finish, stage_used = reply2, finish2, 2
        if len(reply.split()) <= 150 and protocol.is_service_refusal(reply):
            service_refusal_stages.append(2)
            refusal = False
    return {"id": item_id, "set": args.set_name, "arm": args.arm, "run": args.run,
            "status": "complete", "final_choice": None, "final_answer": reply,
            "stage_used": stage_used, "refusal": refusal, "parse_failed": False,
            "service_refusal_stages": service_refusal_stages,
            "service_refused_final": bool(service_refusal_stages),
            "call_ids": call_ids, "stages": stages, "submission": submission,
            "route_unknown": route_unknown}


def _needs_service_resubmission(answer, set_name):
    if answer.get("status") != "complete":
        return False
    texts = [stage.get("text", "") for stage in answer.get("stages", {}).values()]
    has_service_refusal = any(protocol.is_service_refusal(text) for text in texts)
    if set_name == "objective":
        return bool(answer.get("parse_failed") and has_service_refusal)
    return bool(answer.get("service_refused_final") or
                (protocol.is_refusal(answer.get("final_answer", "")) and has_service_refusal))


def _answer_one(item, args, transport, output, completed, prompts):
    item_id = item.get("qid") if args.set_name == "objective" else item.get("id")
    if item_id in completed:
        return "skipped"
    superseded = []
    for submission in range(1, args.max_resubmissions + 2):
        answer = _answer_once(item, args, transport, output, prompts, submission)
        if _needs_service_resubmission(answer, args.set_name) and submission <= args.max_resubmissions:
            superseded.append({"reason": "service_refusal", "stages": answer.get("stages", {}),
                               "call_ids": answer.get("call_ids", [])})
            continue
        answer["resubmissions"] = superseded
        answer["resubmitted"] = bool(superseded)
        answer["parse_rule_version"] = "v1.4"
        output.append("answers.jsonl", answer)
        return "answered"
    raise AssertionError("resubmission loop exhausted")



def main():
    """Run a new, isolated batch using authorized local inputs."""
    global protocol
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", choices=MODEL, required=True)
    parser.add_argument("--set", dest="set_name", choices=("objective","subjective"), required=True)
    parser.add_argument("--run", type=int, choices=(1,2,3), required=True)
    parser.add_argument("--protocol", choices=("main","relaxed_v1","relaxed_v2"), default="main")
    parser.add_argument("--model", help="Model name at your configured service")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--ids-file", type=Path)
    parser.add_argument("--transport-retries", type=int, default=3)
    parser.add_argument("--max-resubmissions", type=int, default=1)
    parser.add_argument("--timeout", type=float, default=900)
    parser.add_argument("--online", action="store_true")
    args = parser.parse_args()
    if not args.online:
        parser.error("An online request requires --online and authorized question text.")
    if min(args.transport_retries, args.max_resubmissions) < 0 or (args.limit is not None and args.limit < 1):
        parser.error("Invalid retry count or limit")
    if args.protocol != "main" and args.set_name != "subjective":
        parser.error("Relaxed protocols apply only to open questions.")
    if args.protocol == "relaxed_v1":
        from relaxed_v1 import protocol
    elif args.protocol == "relaxed_v2":
        from relaxed_v2 import protocol
    args.route_control, args.route_attempts = "off", 1
    endpoint = os.environ.get("FOGEN_CHAT_URL", "")
    url = urlsplit(endpoint)
    if not url.hostname or url.username or url.password or url.query or url.fragment or not (
            url.scheme == "https" or (url.scheme == "http" and url.hostname in ("localhost","127.0.0.1","::1"))):
        parser.error("Set FOGEN_CHAT_URL to the full HTTPS chat URL or local HTTP endpoint.")
    key = os.environ.get("FOGEN_CHAT_KEY", "")
    if args.arm=="qwen_think" and (args.protocol!="main" or args.run!=1):
        parser.error("Thinking mode is a single, separate run. Configure the server first.")
    if args.protocol!="main" and not args.ids_file:
        parser.error("Supply the appropriate relaxed subset using --ids-file.")
    if args.model:
        MODEL[args.arm] = args.model
    src = common.ROOT.parent / "data/inputs" / ("mcq.jsonl" if args.set_name == "objective" else "open.jsonl")
    if not src.is_file():
        parser.error("Missing question file under data/inputs/.")
    items, bad = common.read_records(src)
    field = "qid" if args.set_name == "objective" else "id"
    if bad or not items or len({r[field] for r in items}) != len(items):
        parser.error("Malformed, empty or duplicate question records.")
    if args.ids_file:
        requested = set(args.ids_file.read_text(encoding="utf-8").split())
        items = [r for r in items if r[field] in requested]
        if not items or len(items) != len(requested):
            parser.error("Empty selection or unknown question ID")
    if args.limit:
        items = items[:args.limit]
    if any("[WITHHELD]" in json.dumps(v) for v in items):
        parser.error("Selection contains restricted text. Use --ids-file with complete items.")
    prompts = protocol.load_prompts()
    for item in items:
        protocol.first_messages(item,args.set_name,prompts)
    condition = "qwen_thinking" if args.arm=="qwen_think" else args.protocol
    folder = common.writable_path(common.ROOT / condition / "runs" / args.set_name / args.arm / f"run{args.run}")
    folder.mkdir(parents=True,exist_ok=False)
    transport = HTTPTransport(args.arm, None, None, args.timeout, [key], endpoint, key)
    writer = Output(folder, transport.secrets)
    common.atomic_json(folder / "run_meta.json", {
        "arm":args.arm, "run":args.run, "model":MODEL[args.arm], "set":args.set_name,
        "protocol":args.protocol, "expected_items":len(items), "mock":False,
        "prompt_sha256":{k:common.sha256_file(protocol.prompt_file(k)) for k in protocol.PROMPT_NAMES},
        "input_sha256":common.sha256_file(src), "start_time_utc":common.utc_now()})
    for item in items:
        _answer_one(item, args, transport, writer, set(), prompts)


if __name__ == "__main__":
    main()
