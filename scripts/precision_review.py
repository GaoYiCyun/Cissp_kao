"""Apply source-bound editorial corrections, without promoting whole-bank accuracy."""
import copy
import json


def apply_reviews(questions, path, digest):
    data = json.loads(path.read_text(encoding='utf-8'))
    by_id = {q['id']: q for q in questions}
    results = []
    allowed = {'q','q_en','a','b','c','d','a_en','b_en','c_en','d_en','exp','exp_en'}
    seen = set()
    for item in data['items']:
        if item['id'] in seen: raise ValueError('Duplicate precision review')
        seen.add(item['id'])
        q = by_id[item['id']]
        if digest(q) != item['expected_hash']:
            raise ValueError(f"Q{q['id']} changed since precision review; re-review before publishing")
        if not item['references'] or not set(item['changes']).issubset(allowed):
            raise ValueError('Invalid precision review')
        before = copy.deepcopy(q)
        q.update(item['changes'])
        q['detailed_exp'] = q['exp']
        q['quality_flags'] = sorted(set(q['quality_flags']) | {'precision_reviewed_2026_10_16'})
        q['precision_review'] = {'reviewed_at':data['reviewed_at'], 'category':item['category'],
            'reason':item['reason'], 'references':item['references'],
            'reviewer_type':'agent_editorial', 'independent_validation':False,
            'source_hash':item['expected_hash']}
        q['content_hash'] = digest(q)
        results.append({'id':q['id'],'before':before,'after':copy.deepcopy(q)})
    return results
