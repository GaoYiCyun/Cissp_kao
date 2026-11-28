"""One-time, read-only export of legacy review evidence; never exports credentials."""
import hashlib
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ['q', 'q_en', 'a', 'b', 'c', 'd', 'ans', 'exp', 'detailed_exp', 'opt_a_exp', 'opt_b_exp', 'opt_c_exp', 'opt_d_exp', 'domain']


def digest(q):
    content = {k: q.get(k, '') for k in FIELDS}
    content.update({k:q[k] for k in ['a_en','b_en','c_en','d_en','task_id','source_reference','source_page','revision_reason'] if k in q})
    return hashlib.sha256(json.dumps(content, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def main():
    target = ROOT / 'content' / 'legacy_review.json'
    if target.exists():
        raise SystemExit('Review snapshot already exists; preserve it and use editorial revisions.')
    source = json.loads((ROOT / 'content/static_questions_source.json').read_text(encoding='utf-8'))
    with sqlite3.connect((ROOT / 'data/cissp.db').resolve().as_uri() + '?mode=ro', uri=True) as con:
        con.row_factory = sqlite3.Row
        rows = [dict(r) for r in con.execute('SELECT p.*, b.slug FROM practice_questions p JOIN question_banks b ON p.bank_id=b.id')]
    records = {}
    norm = lambda text: re.sub(r'\s+', ' ', text or '').strip().casefold()
    for q in source:
        candidates = [r for r in rows if norm(r['prompt']) == norm(q.get('q_en'))]
        exact = [r for r in candidates if r['answer_key'] == q['ans'] and all(norm(r[f'option_{k}_zh']) == norm(q[k]) for k in 'abcd')]
        row = exact[0] if len(exact) == 1 else None
        blocked = any(r['is_disabled'] or r['needs_review'] or r['qa_status'] == 'source_blocked' for r in candidates)
        records[str(q['id'])] = {
            'source_hash': digest(q), 'blocked': blocked,
            'match': 'exact_options' if row else 'ambiguous' if candidates else 'unmapped',
            'legacy_qa': row['qa_status'] if row else 'unverified',
            'source_question_id': row['id'] if row else None,
            'source_bank': row['slug'] if row else 'unknown',
            'source_page': row['source_page'] if row else None,
            'source_reference': Path(row['source_reference'].replace('\\', '/')).name if row else '',
            'reviewed_at': row['reviewed_at'] if row else None,
            'reviewer_type': 'legacy_unknown',
            **{f'{k}_en': row[f'option_{k}'] if row else '' for k in 'abcd'},
        }
    target.write_text(json.dumps(records, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Exported {len(records)} legacy evidence records. No semantic approval inferred.')


if __name__ == '__main__':
    main()
