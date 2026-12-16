"""Independent two-pass error classification and adjudication on authorized inputs."""
from pathlib import Path
import argparse
import concurrent.futures
import csv
import hashlib
import json
import os
import random
import re
import sys
import time

import requests

HERE = Path(__file__).resolve().parents[2] / "work/error_coding"
PROMPTS = Path(__file__).resolve().parents[1] / "prompts/error_coding"
MODEL = os.environ.get("FOGEN_JUDGE_MODEL", "claude-opus-5-5")
BATCH = 25
SEED = 20261119
TYPE_RETRY = 1          # one parse retry per request, as specified
BATCH_TRIES = 3         # whole-batch attempts before the batch is given up
SLEEP = 3.0
TYPES = ['NUMERIC', 'ENTITY', 'DIRECTION', 'OVERGENERAL', 'CONCEPT', 'OTHER']
GROUPS = {'NUMERIC': 'knowledge_error', 'ENTITY': 'knowledge_error',
          'DIRECTION': 'knowledge_error', 'CONCEPT': 'knowledge_error',
          'OVERGENERAL': 'rigour', 'OTHER': 'rigour'}

SYSTEM_PROMPT = (PROMPTS / "prompt_system.txt").read_text(encoding="utf-8")
ADJ_PROMPT = (PROMPTS / "prompt_system_adjudication.txt").read_text(encoding="utf-8")
assert ADJ_PROMPT.startswith(SYSTEM_PROMPT)
ADJ_SUFFIX = ADJ_PROMPT[len(SYSTEM_PROMPT):]
PROMPT_FILES = {'system': 'prompt_system.txt', 'adjudication_system': 'prompt_system_adjudication.txt'}


def utcnow():
    return time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime()) + 'Z'


def load_config():
    from urllib.parse import urlsplit
    url, token = os.environ["FOGEN_JUDGE_URL"], os.environ["FOGEN_JUDGE_KEY"]
    u = urlsplit(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password or u.query or u.fragment or not token:
        raise ValueError("Configure the HTTPS chat endpoint and credentials.")
    return url, token


def parse_labels(content, expected_ids):
    """Strict parse: exactly the expected label_ids, each once, valid type, non-empty reason."""
    if not isinstance(content, str):
        raise ValueError('content is not a string')
    text = content.strip()
    if text.startswith('```'):
        m = re.fullmatch(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.S | re.I)
        if not m:
            raise ValueError('fenced block is malformed')
        text = m.group(1).strip()
    obj = json.loads(text)
    if not isinstance(obj, dict) or set(obj) != {'labels'}:
        raise ValueError('top level must be exactly {"labels": [...]}')
    labels = obj['labels']
    if not isinstance(labels, list) or len(labels) != len(expected_ids):
        raise ValueError(f'expected {len(expected_ids)} labels, got '
                         f'{len(labels) if isinstance(labels, list) else type(labels).__name__}')
    out = {}
    for item in labels:
        if not isinstance(item, dict) or set(item) != {'label_id', 'type', 'reason'}:
            raise ValueError('each label must have exactly label_id, type, reason')
        lid, typ, reason = item['label_id'], item['type'], item['reason']
        if lid not in expected_ids:
            raise ValueError('unexpected label_id ' + str(lid))
        if lid in out:
            raise ValueError('duplicate label_id ' + str(lid))
        if typ not in TYPES:
            raise ValueError('bad type ' + str(typ))
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('empty reason for ' + lid)
        out[lid] = {'type': typ, 'reason': reason.strip()}
    missing = set(expected_ids) - set(out)
    if missing:
        raise ValueError('missing label_ids ' + ','.join(sorted(missing)[:5]))
    return out


class Caller:
    def __init__(self, url, key, workers):
        self.url, self.key, self.workers = url, key, workers
        self.log = open(os.path.join(HERE, 'calls.jsonl'), 'a', encoding='utf-8')
        self.lock = __import__('threading').Lock()

    def call(self, system, user, tag):
        body = {'model': MODEL,
                'messages': [{'role': 'system', 'content': system},
                             {'role': 'user', 'content': user}]}
        start = time.monotonic()
        rec = {'tag': tag, 'model': MODEL, 'started_at': utcnow()}
        try:
            r = requests.post(self.url, json=body,
                              headers={'Authorization': 'Bearer ' + self.key}, timeout=900, allow_redirects=False)
            rec['http_status'] = r.status_code
            try:
                raw = r.json()
            except ValueError:
                raw = {'unparsed_body': r.text[:2000]}
            rec['usage'] = raw.get('usage') if isinstance(raw, dict) else None
            rec['response_model'] = raw.get('model') if isinstance(raw, dict) else None
            try:
                content = raw['choices'][0]['message']['content']
            except (KeyError, IndexError, TypeError):
                content = None
            rec['error'] = None if r.status_code == 200 else f'HTTP {r.status_code}'
        except requests.RequestException as exc:
            raw, content = None, None
            rec['http_status'] = None
            rec['error'] = type(exc).__name__
        rec['latency_seconds'] = round(time.monotonic() - start, 3)
        rec['finished_at'] = utcnow()
        rec['input_chars'] = len(system) + len(user)
        rec['content_chars'] = len(content) if isinstance(content, str) else 0
        with self.lock:
            self.log.write(json.dumps(rec, ensure_ascii=False) + '\n')
            self.log.flush()
        return content, rec


def build_items(rows, prior=None):
    items = []
    for r in rows:
        it = {'label_id': r['label_id'], 'question_en': r['question_en'],
              'required_fact_en': r['required_fact_en'],
              'accepted_equivalents': r['accepted_equivalents'],
              'numeric_rule': r['numeric_rule'], 'answer_en': r['answer_en'],
              'judge_reason': r['judge_reason']}
        if prior is not None:
            p = prior[r['label_id']]
            it['prior_coding_1'] = p['pass1']
            it['prior_coding_2'] = p['pass2']
        items.append(it)
    return items


def run_batch(caller, batch, system, pass_name, idx):
    ids = {r['label_id'] for r in batch}
    user = json.dumps(build_items(batch, caller.prior), ensure_ascii=False)
    last = None
    for attempt in range(BATCH_TRIES):
        for t in range(TYPE_RETRY + 1):
            tag = f'{pass_name}|b{idx:03d}|a{attempt}|p{t}'
            content, rec = caller.call(system, user, tag)
            if rec.get('error'):
                last = rec['error']
                if 'HTTP 429' in str(last) or 'HTTP 5' in str(last):
                    break
                continue
            try:
                return parse_labels(content, ids), rec
            except (ValueError, json.JSONDecodeError) as exc:
                last = type(exc).__name__ + ': ' + str(exc)[:200]
        time.sleep(SLEEP * (attempt + 1))
    return None, {'error': last}


def read_done(path, ncols=3):
    """label_id -> {col: val} rows already written."""
    if not os.path.exists(path):
        return {}
    out = {}
    with open(path, newline='', encoding='utf-8') as fh:
        for r in csv.DictReader(fh):
            out[r['label_id']] = r
    return out


def write_rows(path, fieldnames, rows):
    with open(path, 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in fieldnames})


def sort_key(lid):
    return int(lid[1:])


def shuffled_batches(rows, pass_no, limit=0):
    """Batch membership is the same for every pass; only the order inside each batch
    differs per pass. Identical request bytes across passes would be served from the
    relay's prefix cache and could make the two passes agree for reasons unrelated to
    the coding, so items are reordered inside each 25-item batch per pass."""
    fixed = rows[:]
    random.Random(SEED).shuffle(fixed)
    batches = []
    for i in range(0, len(fixed), BATCH):
        b = fixed[i:i + BATCH]
        random.Random(SEED * 10 + pass_no * 1000 + i).shuffle(b)
        batches.append(b)
    return batches[:limit] if limit else batches


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--passes', default='1,2,3')
    ap.add_argument('--workers', type=int, default=4)
    ap.add_argument('--limit', type=int, default=0, help='batches per pass (smoke test)')
    ap.add_argument('--online', action='store_true')
    args = ap.parse_args()
    if not args.online:
        ap.error('Requires --online and authorized local coding inputs.')
    want = {p.strip() for p in args.passes.split(',') if p.strip()}

    rows = list(csv.DictReader(open(os.path.join(HERE, 'codes_input.csv'), encoding='utf-8')))
    key = {r['label_id']: r for r in csv.DictReader(
        open(os.path.join(HERE, 'codes_key.csv'), encoding='utf-8'))}
    if set(r['label_id'] for r in rows) != set(key) or len(rows) != len(key):
        sys.stderr.write('codes_input.csv and codes_key.csv disagree on label_ids\n')
        sys.exit(1)

    url, apikey = load_config()
    caller = Caller(url, apikey, args.workers)
    caller.prior = None

    sha_sys = hashlib.sha256(SYSTEM_PROMPT.encode('utf-8')).hexdigest()
    sha_adj = hashlib.sha256((SYSTEM_PROMPT + ADJ_SUFFIX).encode('utf-8')).hexdigest()

    summary = {}
    for p in ('1', '2'):
        path = os.path.join(HERE, f'labels_pass{p}.csv')
        done = read_done(path)
        todo = [r for r in rows if r['label_id'] not in done]
        todo.sort(key=lambda r: sort_key(r['label_id']))
        batches = shuffled_batches(todo, int(p), args.limit)
        print(f'pass {p}: {len(done)} done, {len(todo)} to code, {len(batches)} batches',
              flush=True)
        if p in want and batches:
            got = {}
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
                futs = {ex.submit(run_batch, caller, b, SYSTEM_PROMPT, f'pass{p}', i): b
                        for i, b in enumerate(batches, 1)}
                for fut in concurrent.futures.as_completed(futs):
                    labels, rec = fut.result()
                    if labels is None:
                        sys.stderr.write(f'pass {p}: batch failed: {rec.get("error")}\n')
                        continue
                    got.update(labels)
                    print(f'  pass {p}: {len(got)}/{len(todo)}', end='\r', flush=True)
            print(f'  pass {p}: coded {len(got)} this run', flush=True)
            allrows = dict(done)
            for lid, v in got.items():
                allrows[lid] = {'label_id': lid, 'type': v['type'], 'reason': v['reason']}
            write_rows(path, ['label_id', 'type', 'reason'],
                       sorted(allrows.values(), key=lambda r: sort_key(r['label_id'])))
            summary[f'pass{p}'] = len(allrows)

    # ---- pass 3: adjudicate disagreements ----
    p1 = read_done(os.path.join(HERE, 'labels_pass1.csv'))
    p2 = read_done(os.path.join(HERE, 'labels_pass2.csv'))
    common = sorted(set(p1) & set(p2), key=sort_key)
    disagree = [lid for lid in common if p1[lid]['type'] != p2[lid]['type']]
    print(f'pass 3: {len(common)} items coded in both passes, {len(disagree)} disagree', flush=True)
    path3 = os.path.join(HERE, 'labels_adjudicated.csv')
    done3 = read_done(path3)
    rows_by_id = {r['label_id']: r for r in rows}
    todo3 = [rows_by_id[lid] for lid in disagree if lid not in done3]
    caller.prior = {lid: {'pass1': {'type': p1[lid]['type'], 'reason': p1[lid]['reason']},
                          'pass2': {'type': p2[lid]['type'], 'reason': p2[lid]['reason']}}
                    for lid in (r['label_id'] for r in todo3)}
    todo3.sort(key=lambda r: sort_key(r['label_id']))
    batches3 = [todo3[i:i + BATCH] for i in range(0, len(todo3), BATCH)]
    if args.limit:
        batches3 = batches3[:args.limit]
    print(f'pass 3: {len(done3)} done, {len(todo3)} to adjudicate, {len(batches3)} batches',
          flush=True)
    adj_system = SYSTEM_PROMPT + ADJ_SUFFIX
    if '3' in want and batches3:
        got = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(run_batch, caller, b, adj_system, 'pass3', i): b
                    for i, b in enumerate(batches3, 1)}
            for fut in concurrent.futures.as_completed(futs):
                labels, rec = fut.result()
                if labels is None:
                    sys.stderr.write(f'pass 3: batch failed: {rec.get("error")}\n')
                    continue
                for lid, v in labels.items():
                    got[lid] = {'label_id': lid, 'type': v['type'], 'reason': v['reason'],
                                'pass1_type': p1[lid]['type'], 'pass2_type': p2[lid]['type']}
                print(f'  pass 3: {len(got)}/{len(todo3)}', end='\r', flush=True)
        print(f'  pass 3: adjudicated {len(got)} this run', flush=True)
        allrows = dict(done3)
        for lid, v in got.items():
            allrows[lid] = {**{k: v[k] for k in ('label_id', 'type', 'reason')},
                            'pass1_type': p1[lid]['type'], 'pass2_type': p2[lid]['type']}
        write_rows(path3, ['label_id', 'type', 'reason', 'pass1_type', 'pass2_type'],
                   sorted(allrows.values(), key=lambda r: sort_key(r['label_id'])))
    done3 = read_done(path3)

    # ---- final labels ----
    final = []
    for lid in sorted(p1, key=sort_key):
        t1 = p1[lid]['type']
        t2 = p2.get(lid, {}).get('type', '')
        if t1 == t2:
            typ, adj, reason = t1, 0, p1[lid]['reason']
        elif lid in done3:
            typ, adj, reason = done3[lid]['type'], 1, done3[lid]['reason']
        else:
            typ, adj, reason = t1, 0, p1[lid]['reason']  # adjudication still missing
        k = key[lid]
        final.append({'label_id': lid, 'type': typ, 'group': GROUPS[typ],
                      'adjudicated': adj, 'reason': reason,
                      'pass1_type': t1, 'pass2_type': t2,
                      'gen': k['gen'], 'run': k['run'], 'presentation_id': k['presentation_id'],
                      'base_id': k['base_id'], 'fact_id': k['fact_id'],
                      'subgroup': k['subgroup'], 'q_type': k['q_type'],
                      'has_numeric_rule': k['has_numeric_rule']})
    write_rows(os.path.join(HERE, 'codes_final.csv'),
               ['label_id', 'type', 'group', 'adjudicated', 'reason', 'pass1_type', 'pass2_type',
                'gen', 'run', 'presentation_id', 'base_id', 'fact_id', 'subgroup', 'q_type',
                'has_numeric_rule'], final)

    meta_path = os.path.join(HERE, 'run_meta.json')
    meta = json.load(open(meta_path, encoding='utf-8')) if os.path.exists(meta_path) else {}
    meta.update({
        'model': MODEL,

        'group': 'default',
        'temperature': 'not sent (relay default)',
        'system_prompt_sha256': sha_sys,
        'adjudication_prompt_sha256': sha_adj,
        'system_prompt_files': PROMPT_FILES,
        'batch_size': BATCH,
        'workers': args.workers,
        'seed': SEED,
        'max_parse_retries_per_request': TYPE_RETRY,
        'max_batch_tries': BATCH_TRIES,
        'n_items': len(rows),
        'n_pass1': len(p1), 'n_pass2': len(p2),
        'n_disagree_6type': len(disagree), 'n_adjudicated': len(done3),
        'n_final': len(final),
        'codes_input_sha256': hashlib.sha256(
            open(os.path.join(HERE, 'codes_input.csv'), 'rb').read()).hexdigest(),
        'updated_at': utcnow(),
    })
    json.dump(meta, open(meta_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(json.dumps({k: meta.get(k) for k in ('n_items', 'n_pass1', 'n_pass2',
                                               'n_disagree_6type', 'n_adjudicated', 'n_final')}))


if __name__ == '__main__':
    main()
