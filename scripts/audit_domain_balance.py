"""
深入分析 Domain 1 中可能偏離 CISSP 核心的題目。
特別找出那些看起來更像醫療資訊管理、純業務或通用 IT 的題目。
"""
import json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
questions = json.load(open('questions.json', encoding='utf-8'))

# 這些英文關鍵字出現但沒有安全脈絡，很可能是偏離的題目
NON_SECURITY_EN_PATTERNS = [
    # 醫療系統具體管理
    (r'medical software', 'Medical software ops'),
    (r'accounting software', 'Accounting software'),
    (r'electronic health record.*access pattern', 'EHR access pattern'),
    (r'gap analysis.*transaction set', 'Gap analysis - transactions'),
    (r'data content.*available.*through', 'Data availability gap'),
    (r'regulatory.*report.*gap', 'Regulatory gap analysis'),
    # 純業務流程
    (r'purchase order.*process(?! security)', 'PO process'),
    (r'invoice.*approval(?! security)', 'Invoice approval'),
    (r'budget.*allocation(?! risk)', 'Budget allocation'),
    # CISSP 相關但出自非CISSP書的題目
    (r'all.in.one.*shon harris', 'Shon Harris textbook'),
    (r'cissp prep guide.*krutz', 'Krutz textbook'),
]

# 看 Domain 分布不均
domain_1 = [q for q in questions if q.get('domain', '').startswith('Domain 1')]
domain_2 = [q for q in questions if q.get('domain', '').startswith('Domain 2')]
print(f"Domain 1: {len(domain_1)} questions (should be ~200-300 in real CISSP)")
print(f"Domain 2: {len(domain_2)} questions (should be ~50-100)")
print()

# 找出 EN prompt 中缺乏安全關鍵字且題目可疑的
SECURITY_KEYWORDS_EN = [
    'security', 'secure', 'access control', 'authentication', 'authorization',
    'encrypt', 'decrypt', 'risk', 'threat', 'vulnerability', 'attack',
    'audit', 'monitor', 'incident', 'policy', 'compliance', 'privacy',
    'confidential', 'integrity', 'availability', 'firewall', 'intrusion',
    'malware', 'forensic', 'penetration', 'certificate', 'key management',
    'identity', 'privilege', 'classified', 'clearance', 'disaster recovery',
    'business continuity', 'cryptograph', 'hashing', 'digital signature',
    'trusted', 'covert channel', 'accountability', 'non-repudiation',
    'separation of duties', 'least privilege', 'need to know',
]

questionable = []
for q in questions:
    en = (q.get('q_en', '') or '').lower()
    zh = (q.get('q', '') or '') + (q.get('a','') or '') + (q.get('b','') or '') + (q.get('c','') or '') + (q.get('d','') or '')
    has_security = any(kw in en for kw in SECURITY_KEYWORDS_EN)
    
    # Check specific non-security patterns
    for pattern, label in NON_SECURITY_EN_PATTERNS:
        if re.search(pattern, en, re.IGNORECASE):
            questionable.append({
                'id': q['id'],
                'domain': q.get('domain', '?'),
                'reason': f'Pattern: {label}',
                'q_zh': (q.get('q', '') or '')[:80],
                'q_en': en[:100],
            })
            break

print(f"Definitively questionable (by EN pattern): {len(questionable)}")
for item in questionable:
    print(f"\n  Q#{item['id']} [{item['reason']}]")
    print(f"  ZH: {item['q_zh']}")
    print(f"  EN: {item['q_en']}")

# 也看看 Domain 分配是否合理
print("\n\nExpected vs Actual Domain Distribution:")
print(f"{'Domain':<50} {'Actual':>7} {'Expected':>9} {'Ratio':>7}")
print(f"{'-'*50} {'------':>7} {'--------':>9} {'-----':>7}")

expected = {
    'Domain 1: 安全與風險管理': 300,
    'Domain 2: 資產安全': 120,
    'Domain 3: 安全架構與工程': 180,
    'Domain 4: 通訊與網路安全': 150,
    'Domain 5: 身分識別與存取管理': 120,
    'Domain 6: 安全評估與測試': 100,
    'Domain 7: 安全維運': 150,
    'Domain 8: 軟體開發安全': 100,
}
from collections import Counter
domain_dist = Counter(q.get('domain', 'Unknown') for q in questions)
total = len(questions)
exp_total = sum(expected.values())
for d, exp in expected.items():
    act = domain_dist.get(d, 0)
    exp_pct = exp / exp_total * total
    ratio = act / exp_pct if exp_pct > 0 else 0
    flag = '<<< IMBALANCED' if ratio > 3 or ratio < 0.3 else ''
    print(f"  {d[:48]:<50} {act:>7} {exp_pct:>9.0f} {ratio:>7.1f}x {flag}")
