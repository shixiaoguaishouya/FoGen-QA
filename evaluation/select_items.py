"""List usable presentation IDs. One per line. Always excludes incomplete fields."""
from pathlib import Path
import csv
import json
import argparse

root=Path(__file__).resolve().parents[1]
def read(path):
    with (root/path).open(encoding='utf8') as f:
        for line in f:
            if '[WITHHELD]' not in line:
                yield json.loads(line)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',choices=['objective','subjective','relaxed_gpt_v2','relaxed_qwen_v1'])
    args=parser.parse_args()
    if args.task=='objective':
        for v in read('data/inputs/mcq.jsonl'):
            print(v['qid'])
        return
    with (root/'data/scoring/presentation_fact_map.csv').open() as f:
        mapping={v['presentation_id']:v['base_id'] for v in csv.DictReader(f)}
    with (root/'data/metadata/subsets.csv').open() as f:
        ids={v['id'] for v in csv.DictReader(f) if v['subset']==args.task}
    complete={v['base_id'] for v in read('data/scoring/base_factset.jsonl')}
    for v in read('data/inputs/open.jsonl'):
        if mapping[v['id']] in complete and (args.task=='subjective' or v['id'] in ids):
            print(v['id'])

if __name__=='__main__':
    main()
