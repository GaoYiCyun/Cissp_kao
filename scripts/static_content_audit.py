"""Reproducible risk inventory, never a semantic approval or accuracy score."""
import re
from collections import Counter, defaultdict


def audit(questions, originals, report):
    originals = {q['id']: q for q in originals}
    by_id = {q['id']: q for q in questions}
    rows = []
    for q in questions:
        issues = []
        if not q.get('precision_review') and q.get('reviewer_type') != 'agent_editorial':
            issues.append('semantic_review_pending')
        if not q.get('task_id'): issues.append('task_missing')
        if not q.get('source_reference'): issues.append('source_missing')
        if any(not q.get(k+'_en') for k in 'abcd'): issues.append('english_options_missing')
        if not q.get('shuffle_safe'): issues.append('fixed_option_order')
        if 'historical_supplement' in q.get('quality_flags', []): issues.append('historical_topic')
        lengths = [len(q[k]) for k in 'abcd']
        correct = ord(q['ans']) - ord('A')
        if lengths[correct] > max(n for i,n in enumerate(lengths) if i != correct):
            issues.append('answer_length_cue')
        rows.append({'id':q['id'], 'status':q['content_status'], 'issues':issues,
                     'original':originals.get(q['id']), 'related_ids':[]})
    # Similarity is a review hint only: shared prompts can have different valid options.
    buckets = defaultdict(set)
    shingles = {}
    for q in questions:
        words = re.findall(r'[a-z0-9]+', q['q_en'].lower())
        tokens = {' '.join(words[i:i+3]) for i in range(max(0,len(words)-2))}
        shingles[q['id']] = tokens
        for token in tokens: buckets[token].add(q['id'])
    pairs = set()
    for ids in buckets.values():
        if len(ids)>100: continue
        for a in ids:
            for b in ids:
                if a < b: pairs.add((a,b))
    related = defaultdict(list)
    for a,b in sorted(pairs):
        x,y = shingles[a],shingles[b]
        if len(x|y) >= 5 and len(x&y)/len(x|y) >= .72:
            related[a].append(b); related[b].append(a)
    for row in rows:
        row['related_ids'] = related[row['id']]
        if row['related_ids']: row['issues'].append('near_duplicate_candidate')
    for excluded in report['excluded']:
        rows.append({'id':excluded['id'], 'status':'excluded', 'issues':[excluded['reason']],
                     'original':originals.get(excluded['id']), 'related_ids':[excluded['retained_id']] if excluded.get('retained_id') else []})
    return {'schema_version':1, 'bank_version':report['version'],
            'notice':'風險提示不代表錯題；AI 編修不是獨立正確率驗證。',
            'issue_counts':dict(Counter(issue for row in rows for issue in row['issues'])),
            'task_coverage':dict(sorted(Counter(q['task_id'] for q in questions if q.get('task_id')).items())),
            'items':sorted(rows,key=lambda r:r['id'])}
