"""Cross-check manuscript counts, answer texts, scoring, and matched human data offline."""
import csv
import json
import sys
from collections import defaultdict, Counter
from pathlib import Path
from statistics import mean

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / 'evaluation' / d) for d in ('answering', 'scoring')]
from protocol import parse_choice
from aggregate import derive_category
from build_units import normalize_answer
from score_objective import _score_records

def table(name):
    with (root/name).open(encoding='utf-8-sig', newline='') as f:
        yield from csv.DictReader(f)

def indexed(name, field):
    return {v[field]:v for v in table(name)}

def check(test, key):
    if not test:
        raise ValueError(f'Unexpected data at {key}')

def source(number):
    return table(next((root/'source_data/main_tables').glob(f'Table{number}_*.csv')))

def figures(key):
    return table(next((root/'figures/data').glob(f'图{key}_*.csv')))

def attributes():
    labels = indexed('data/metadata/item_labels.csv','item_id')
    merged = indexed('data/metadata/subjective_ktype_merged.csv','item_id')
    facts = list(table('data/metadata/fact_attributes.csv'))
    journals = Counter()
    for row in table('data/questions/mcq.csv'):
        j = row['journal']
        if j == 'FSIG':
            j = 'FSI: Genetics Supplement Series' if 'fsigss' in row['doi'].lower() else 'FSI: Genetics'
        journals[j.replace('Jounal','Journal').split('-2005')[0].lower()] += 1
    papers = list(source(1))
    for v in papers[:-1]:
        check(journals[v['journal'].lower()]==int(v['mcq']), v)
    check(sum(int(v['articles']) for v in papers[:-1])==8308 and sum(journals.values())==7410, 'Table 1')
    for v in source(2):
        ids = {k for k,t in labels.items() if t['dataset']==v['dataset'] and
               (not v['subgroup'] or groups[k]==v['subgroup'])}
        fs = [t for t in facts if t['base_id'] in ids]
        check([len(ids),len({labels[k]['doc_id'] for k in ids}),len(fs),sum(int(t['has_numeric_rule']) for t in fs)]
              ==[int(v[k]) for k in ('questions','articles','required','numeric_facts')],v)
    dimensions = {'Knowledge type':'angle1_knowledge_type','Specificity':'specialization',
                  'Exposure':'angle3_exposure_position','Consequence':'consequence'}
    mapping = {'Numerical':'numeric','Single-paper':'single_paper_specific','Body text':'body',
               'Figure caption':'caption','Several places':'multiple','Experimental operation':'affects_experimental_operation',
               'Identification conclusion':'directly_affects_identification_conclusion'}
    for v in source(3):
        field = dimensions[v['attribute']]
        level = mapping.get(v['level'],v['level'].lower().replace(' ','_').replace('-','_'))
        for ds in ('MCQ','G400','GK100'):
            if not v[ds]: continue
            n = sum((merged[k]['ktype_merged'] if field=='angle1_knowledge_type' and k in merged else t[field])==level
                    for k,t in labels.items() if t['dataset']==('objective' if ds=='MCQ' else ds))
            check(n==int(v[ds]), (ds,v,n))
    codes={(t['gen'],t['presentation_id'],t['run'],t['fact_id'],t['type']) for t in table('results/error_types.csv')}
    for v in source(4):
        for run in v['candidate_runs'].split('|'):
            check((v['gen'],v['presentation_id'],run,v['fact_id'],v['type']) in codes,v)
    print('Tables 1–4 and attribute totals verified against available records.')

def humans():
    raw=list(table('results/human/responses.csv'))
    person=lambda x:(x['participant_id'],x['qid'])
    records={person(t):t for t in raw}
    scores=list(table('results/human/scores.csv'))
    facts=defaultdict(dict)
    rules=defaultdict(set)
    for x in table('data/metadata/fact_attributes.csv'): rules[x['base_id']].add(x['fact_id'])
    for x in table('results/human/fact_scores.csv'):
        f=facts[person(x)]
        check(x['fact_id'] not in f and x['label'] in ('CORRECT','CONTRADICTED','MISSING'),person(x))
        f[x['fact_id']]=x['label']
    check(len(facts)==450 and sum(map(len,facts.values()))==942,'human facts')
    check(len(records)==len(raw)==len(scores)==750 and {person(t) for t in scores}==records.keys(),'people')
    by_item=defaultdict(list)
    for i in range(1,7):
        p=f'P{i:02}'
        c=Counter((x['task'],x['subgroup']) for (k,q),x in records.items() if k==p)
        check(c=={('MCQ',''):50,('GK100',''):25,('G400','self_contained'):25,('G400','source_dependent'):25},p)
    for t in scores:
        k=person(t)
        q=k[1]
        rec=records[k]
        if q in keys:
            check(float(t['score'])==(rec['answer']==keys[q]),k)
        else:
            b=present[q]['base_id']
            if rec['subgroup']:
                check(rec['subgroup']=={'self':'self_contained','dep':'source_dependent'}[groups[b]],k)
            check(facts[k].keys()==rules[b],k)
            labels=Counter(facts[k].values())
            check(len(facts[k])==int(t['required']) and all(labels[l.upper()]==int(t[l]) for l in ('correct','missing','contradicted')),k)
            check(float(t['score'])==labels['CORRECT']/len(facts[k]),k)
            flags={f:t[f]=='True' for f in ('substantive_answer','explicit_refusal','evidence_insufficiency_statement')}
            check(t['category']==derive_category(dict(fact_labels=[dict(label=v) for v in facts[k].values()],**flags)),k)
        by_item[q].append(float(t['score']))
    check(len(by_item)==125 and all(len(v)==6 for v in by_item.values()),'matched questions')
    for v in table('analysis/inputs/paired_long.csv'):
        if v['grp']=='human':
            check(abs(mean(by_item[v['qid']])-float(v['score']))<1e-12,v['qid'])
    print('Human reference verified: 6 participants, 750 responses, 942 fact labels.')

def models():
    long={(t['qid'],t['model'],t['run']):int(t['correct']) for t in table('analysis/inputs/objective_long.csv')}
    matched={v['qid'] for v in table('analysis/inputs/paired_long.csv')}
    summary={}
    arms=defaultdict(list)
    for name in ['main','qwen_thinking']:
        mismatch=0
        for v in table(f'results/{name}/answers/objective.csv'):
            q,m,r=v['id'],v['gen'],v['run']
            check(bool(v['followup_text'])==(v['stage_used']=='2'),(q,m,r))
            if v['stage_used']=='2' and name=='main':check(q not in matched,'MCQ follow-up on matched subset')
            final = v['followup_text'] or v['initial_text']
            if (parse_choice(final) or '')!=v['final_choice']:mismatch+=1
            hit=int(v['final_choice']==keys[q])
            if name=='main':check(hit==long[q,m,r[-1]],(q,m,r))
            arms[m,r].append(v)
        check(mismatch == 0, name + ' MCQ parser mismatch')
        print(name,'MCQ parser differences relative to retained choices:',mismatch)
    for m,r in arms:
        vl=arms[m,r]
        sc=_score_records([dict(v,stage_used=int(v['stage_used']),parse_failed=v['parse_failed']=='1') for v in vl],keys)
        check(sc['terminal']==7410 and sc['unknown_qid']==0,(m,r))
        summary.setdefault(m,[]).append(sc['accuracy'])
    exceptions={(v['gen'],v['run'],v['presentation_id'],v['stage']):v['answer_en'] for v in table('results/main/normalized_exceptions.csv')}
    open_scores=defaultdict(list)
    for ex in ['main','qwen_thinking','relaxed/gpt_v2','relaxed/qwen_v1']:
        ans={(v['gen'],v['run'],v['id']):v for v in table(f'results/{ex}/answers/subjective.csv')}
        for u in table(f'results/{ex}/per_unit.csv'):
            k=u['gen'],u['run'],u['presentation_id']
            text=ans[k]['initial_text' if u['stage']=='1' else 'followup_text']
            norm=normalize_answer(text)[0]
            check(text and norm==(exceptions.get((*k,u['stage']),text) if ex=='main' else text),k)
            if u['is_final']=='True' and ex in ('main','qwen_thinking'):
                open_scores[u['gen'],u['set']].append(float(u['fcr']))
    for v in figures(2):
        if v['panel']=='a':check(abs(mean(summary[v['model']])-float(v['est']))<=0.00051,v)
        if v['panel']=='b' and v['set'] in ('GK100','G400'):
            check(abs(mean(open_scores[v['model'],v['set']])-float(v['est']))<=0.00051,v)
    for m,values in summary.items():
        print(m, *(f'{v:.6f}' for v in (mean(values),mean(open_scores[m,'GK100']),mean(open_scores[m,'G400']))))
    print('The three columns are final MCQ accuracy, GK100 FCR and G400 FCR.')

keys={x['qid']:x['key'] for x in table('data/scoring/mcq_keys.csv')}
present=indexed('data/scoring/presentation_fact_map.csv','presentation_id')
groups={v['base_id']:v['subgroup'] for v in map(json.loads,(root/'data/questions/g400.jsonl').read_text().splitlines())}
if __name__=='__main__':
    attributes()
    humans()
    models()
