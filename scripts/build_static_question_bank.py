"""Deterministic release from versioned content; no DB, network or model calls."""
import argparse
import hashlib
import json
import re
import os
import tempfile
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.export_static_review import digest
from scripts.static_content_audit import audit

NAMES = ['安全與風險管理', '資產安全', '安全架構與工程', '通訊與網路安全', '身分識別與存取管理 (IAM)', '安全評估與測試', '安全營運', '軟體開發安全']
FIXES = {9:(1,'1.6'),14:(1,'1.9'),17:(1,'1.3'),53:(6,'6.2'),373:(3,'3.7'),1440:(1,'1.12'),1455:(1,'1.7'),1463:(1,'1.4'),1600:(7,'7.2'),1659:(4,'4.3'),1683:(4,'4.1'),1765:(7,'7.11'),1772:(7,'7.11')}
BLOCKED = {1138,1502,1531,1573,1686,9,14,17,26,49,53,1170,1839}
EXCERPT = re.compile(r'\b(excerpt|chapter|passage|provided text)\b|摘錄|節錄|章節內容', re.I)
POSITION = re.compile(r'all of the above|none of the above|both [A-D] and [A-D]|以上皆|以上都|上述皆|上述所有', re.I)
LETTERS = re.compile(r'(?<![A-Za-z0-9_])[A-D](?![A-Za-z0-9_])')


def normalize(text):
    return re.sub(r'\s+', ' ', text or '').strip().casefold()


def validate_question(q):
    if not isinstance(q.get('id'), int) or q['id'] <= 0 or q.get('ans') not in ['A','B','C','D']:
        raise ValueError('Invalid ID or answer')
    if any(not isinstance(q.get(k), str) or not q[k].strip() for k in ['q','q_en','a','b','c','d','exp']):
        raise ValueError('Missing text')
    if len({normalize(q[k]) for k in 'abcd'}) != 4:
        raise ValueError('Duplicate options')


def tokenize_references(q):
    fields = ['exp','detailed_exp'] + [f'opt_{k}_exp' for k in 'abcd']
    prefix = re.compile(r'((?:正確答案|答案|選項|選擇|為什麼|為何|Why|Option|Answer)\s*[:：]?\s*\*{0,2}\s*[(（]?)([A-D])(?![A-Za-z0-9])', re.I)
    leading = re.compile(r'(^|\n)(\s*[-*]?\s*\*{0,2})([A-D])(?=\s|[.)）：:、])')
    for field in fields:
        text = prefix.sub(lambda m: m[1]+'{{option:'+m[2].upper()+'}}', q.get(field, ''))
        q[field] = leading.sub(lambda m: m[1]+m[2]+'{{option:'+m[3]+'}}', text)
    unresolved = any(LETTERS.search(re.sub(r'\{\{option:[A-D]\}\}', '', q[f])) for f in fields)
    positional = POSITION.search(' '.join(q.get(k,'') for k in ['q','q_en','a','b','c','d']))
    option_reference = any(LETTERS.search(q.get(k,'')) for k in ['q','q_en','a','b','c','d'])
    q['shuffle_safe'] = not unresolved and not bool(positional) and not option_reference
    if not q['shuffle_safe']: q['quality_flags'].append('fixed_option_order')


def read(name):
    return json.loads((ROOT/'content'/name).read_text(encoding='utf-8'))


def atomic_write(path, content):
    """Keep the previous complete file if writing or replacement fails."""
    path = Path(path)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name+'.', suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content.encode('utf-8') if isinstance(content, str) else content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists(): temporary.unlink()


def build_bank(source=None, database=None):
    originals = json.loads(Path(source).read_text(encoding='utf-8')) if source else read('static_questions_source.json')
    evidence, edits, reviews = read('legacy_review.json'), read('editorial_revisions.json'), read('editorial_reviews.json')
    known = {q['id'] for q in originals}
    originals += [q for q in edits.values() if q['id'] not in known]
    published, excluded = [], []
    for original in originals:
        ident = str(original['id']); legacy = evidence.get(ident, {})
        edited = edits.get(ident); q = dict(edited or original); flags = []
        if edited:
            if reviews.get(ident, {}).get('content_hash') != digest(q):
                excluded.append({'id':q['id'],'reason':'editorial_review_stale'}); continue
            status = 'approved'; flags.append('editorial_reviewed')
        else:
            reason = None
            if legacy.get('source_hash') != digest(original) or legacy.get('blocked'): reason = 'stale_or_blocked_source'
            elif q['id'] in BLOCKED: reason = 'ambiguous_source'
            elif EXCERPT.search(q['q_en']+' '+q['q']): reason = 'missing_source_context'
            if reason:
                excluded.append({'id':q['id'],'reason':reason}); continue
            status = 'provisional'; flags.append('legacy_semantics_unverified')
        try: validate_question(q)
        except ValueError as error:
            excluded.append({'id':q['id'],'reason':str(error)}); continue
        if not edited:
            for key,value in list(q.items()):
                if isinstance(value,str): q[key] = value.replace('HIPPA','HIPAA').replace('特洛伊特洛伊木馬','特洛伊木馬').replace('法規遵循（Compliance）（compliance）','法規遵循（Compliance）')
            if re.search(r'TCSEC|Orange Book|Rainbow Series|\bSLIP\b|\bCSLIP\b|\bQIC\b|8mm tape|floppy',q['q_en'],re.I): flags.append('historical_supplement')
        domain = int(re.search(r'Domain ([1-8])',q['domain'])[1]); task = q.get('task_id')
        if not edited and q['id'] in FIXES:
            domain,task = FIXES[q['id']]; flags.append('domain_corrected')
        q.update(domain_id=domain,domain=f'Domain {domain}: {NAMES[domain-1]}',task_id=task,
                 domain_review_status='reviewed' if edited or q['id'] in FIXES else 'unverified',
                 content_status=status,quality_flags=flags,
                 source_bank='editorial' if edited else legacy.get('source_bank','unknown'),
                 source_reference=q.get('source_reference') or legacy.get('source_reference',''),
                 source_page=q.get('source_page') if edited else legacy.get('source_page'),
                 source_question_id=legacy.get('source_question_id'),
                 reviewed_at=reviews.get(ident,{}).get('reviewed_at') if edited else None,
                 reviewer_type='agent_editorial' if edited else 'legacy_unknown',
                 review_dimensions={k:'reviewed' if edited else 'unverified' for k in ['meaning','answer','translation','outline']},
                 source_content_hash=digest(original))
        for key in 'abcd': q[key+'_en'] = q.get(key+'_en') or legacy.get(key+'_en','')
        tokenize_references(q)
        q['content_hash'] = hashlib.sha256(json.dumps(q,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        published.append(q)
    groups = defaultdict(list)
    for q in published:
        signature = (normalize(q['q_en']),tuple(sorted(normalize(q[k]) for k in 'abcd')),normalize(q[q['ans'].lower()]))
        groups[signature].append(q)
    result, aliases = [], {}
    for group in groups.values():
        group.sort(key=lambda q:(q['content_status']!='approved',q['id'])); winner=group[0]; result.append(winner)
        for q in group[1:]:
            aliases[str(q['id'])]=winner['id']; excluded.append({'id':q['id'],'reason':'exact_duplicate','retained_id':winner['id']})
    result.sort(key=lambda q:q['id'])
    if len({q['id'] for q in result}) != len(result): raise ValueError('Duplicate IDs')
    report = {'version':hashlib.sha256(json.dumps(result,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16],
              'source_questions':len(originals),'published_questions':len(result),'status_counts':dict(Counter(q['content_status'] for q in result)),
              'excluded_questions':len(excluded),'domain_counts':dict(Counter(q['domain_id'] for q in result)),
              'approved_domains':dict(Counter(q['domain_id'] for q in result if q['content_status']=='approved')),
              'question_hashes':{str(q['id']):q['content_hash'] for q in result},
              'fixed_order_questions':sum(not q['shuffle_safe'] for q in result),'aliases':aliases,'excluded':excluded,'accuracy':None}
    return result,report


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--check',action='store_true'); args=parser.parse_args()
    questions,report=build_bank(); payload=json.dumps(questions,ensure_ascii=False,indent=2)+'\n'
    audit_text=json.dumps(audit(questions,read('static_questions_source.json'),report),ensure_ascii=False,indent=2)+'\n'
    assets=['index.html','script.js','quiz-core.js','styles.css','.assetsignore','review.html','review.js','review.css']
    allowed=set(assets+['questions.json','bank-manifest.json','review-data.json'])
    if (ROOT/'dist_static').exists():
        unexpected=[p.name for p in (ROOT/'dist_static').iterdir() if p.name not in allowed]
        if unexpected: raise SystemExit(f'Unexpected deployment files; move outside dist_static: {unexpected}')
    if args.check:
        for name in ['questions.json','dist_static/questions.json']:
            if (ROOT/name).read_text(encoding='utf-8')!=payload: raise SystemExit(f'Stale asset: {name}')
        for name in assets:
            if (ROOT/name).read_bytes()!=(ROOT/'dist_static'/name).read_bytes(): raise SystemExit(f'Stale asset: {name}')
        report_text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
        for name in ['content/static_release_report.json','dist_static/bank-manifest.json','bank-manifest.json']:
            if (ROOT/name).read_text(encoding='utf-8')!=report_text: raise SystemExit(f'Stale manifest: {name}')
        for name in ['review-data.json','dist_static/review-data.json']:
            if (ROOT/name).read_text(encoding='utf-8')!=audit_text: raise SystemExit(f'Stale audit: {name}')
    else:
        (ROOT/'dist_static').mkdir(exist_ok=True)
        for name in ['questions.json','dist_static/questions.json']: atomic_write(ROOT/name,payload)
        report_text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
        for name in ['review-data.json','dist_static/review-data.json']: atomic_write(ROOT/name,audit_text)
        for name in assets: atomic_write(ROOT/'dist_static'/name,(ROOT/name).read_bytes())
        for name in ['content/static_release_report.json','dist_static/bank-manifest.json','bank-manifest.json']: atomic_write(ROOT/name,report_text)
    print(json.dumps({k:v for k,v in report.items() if k not in ['excluded','aliases','question_hashes']}))


if __name__=='__main__': main()
