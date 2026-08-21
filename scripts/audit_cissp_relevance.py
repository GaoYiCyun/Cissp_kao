"""
CISSP 題庫相關性審查腳本：
1. 檢查各 Domain 題目分布
2. 偵測可能不屬於 CISSP 的題目模式
3. 列出可疑題目
4. 輸出統計報告
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
questions = json.load(open('questions.json', encoding='utf-8'))
print(f"Total questions: {len(questions)}\n")

# ─── 1. Domain 分布 ────────────────────────────────────────────────────
domain_counts = defaultdict(int)
for q in questions:
    d = q.get('domain', 'Unknown')
    domain_counts[d] += 1

print("=" * 70)
print("DOMAIN DISTRIBUTION")
print("=" * 70)
for d, n in sorted(domain_counts.items()):
    bar = "█" * (n // 5)
    print(f"  {d[:55]:<55} {n:>4}  {bar}")

# ─── 2. CISSP 核心關鍵字（應出現）────────────────────────────────────────
CISSP_KEYWORDS = [
    '安全', '加密', '存取控制', '身分驗證', '稽核', '風險', '威脅',
    '弱點', '入侵', '防火牆', '惡意', '資安', '資訊安全', '隱私',
    '機密性', '完整性', '可用性', 'CIA', '金鑰', '數位簽章', '憑證',
    '網路', '封包', '協定', 'VPN', '防禦', '事件應變', '備份',
    '稽核日誌', '授權', '政策', '法規遵循', '滲透', '測試',
    '軟體開發', 'SDLC', '密碼', '雜湊', '演算法', '資產',
    '資料分類', '商業持續', 'BCP', 'DRP', '鑑識', 'PKI',
    '社交工程', '釣魚', '勒索', '防毒', 'IDS', 'IPS',
]

# ─── 3. 可疑/非 CISSP 模式偵測 ───────────────────────────────────────────
# 這些模式如果孤立出現（沒有安全上下文），可能是錯置的題目
SUSPICIOUS_PATTERNS = [
    # 醫療/EHR 系統具體操作
    (r'醫療軟體',       '醫療軟體具體操作'),
    (r'會計軟體',       '會計軟體具體操作'),
    (r'醫療記錄系統',   '醫療記錄系統管理'),
    (r'EHR(?!安全|存取|隱私|資安)', 'EHR非安全題目'),
    (r'電子病歷(?!隱私|存取|安全)', '電子病歷操作'),
    (r'差距分析.*(?:醫療|會計|軟體)', '業務差距分析'),
    (r'資料集的差距分析', '資料差距分析（非安全）'),
    (r'法定主管機關報告', '法規遵循上報（可能是非CISSP）'),

    # 純財務/會計
    (r'財務報表(?!安全|稽核)', '財務報表非安全題'),
    (r'資產負債表',     '財務術語'),
    (r'會計準則',       '會計準則'),
    (r'稅務(?!合規|申報)', '稅務相關'),

    # 純 IT 管理（非安全）
    (r'服務台(?!安全|存取|政策)', 'IT服務台（非安全）'),
    (r'幫助台(?!安全|存取)', '幫助台（非安全）'),
    (r'IT服務水準協議', 'SLA（非安全）'),
    (r'服務等級協議(?!安全)', 'SLA（非安全）'),
    (r'專案管理(?!安全|風險)', '純PM題'),
    (r'ITIL(?!安全|合規)', 'ITIL（非安全）'),
    (r'COBIT(?!安全|合規|稽核)', 'COBIT（視上下文）'),

    # 純人力資源
    (r'薪資結構',       '薪資HR題'),
    (r'績效考核(?!安全|存取)', '績效考核HR題'),
    (r'招募(?!背景調查|安全篩選)', '招募HR題'),

    # 純 OSI/網路協定（過於基礎非 CISSP）
    (r'OSI.*第[一二三四五六七]層.*作用(?!安全|攻擊)', 'OSI純基礎題'),

    # 題目疑似來自非 CISSP 教材
    (r'HIPPA',          'HIPPA拼寫錯誤（應為HIPAA）'),
    (r'(?<![A-Z])HIPPA', 'HIPPA拼寫錯誤'),
]

print("\n" + "=" * 70)
print("SUSPICIOUS / POTENTIALLY OFF-TOPIC QUESTIONS")
print("=" * 70)

suspicious_ids = set()
suspicious_details = []

for pattern, label in SUSPICIOUS_PATTERNS:
    regex = re.compile(pattern)
    for q in questions:
        text = (q.get('q', '') or '') + ' ' + (q.get('a','') or '') + ' ' + (q.get('b','') or '') + ' ' + (q.get('c','') or '') + ' ' + (q.get('d','') or '')
        if regex.search(text):
            suspicious_ids.add(q['id'])
            suspicious_details.append({
                'id': q['id'],
                'domain': q.get('domain', '?'),
                'label': label,
                'q': q.get('q', '')[:100],
                'q_en': q.get('q_en', '')[:100],
                'ans': q.get('ans', ''),
            })

# Deduplicate
seen = set()
unique_suspicious = []
for item in suspicious_details:
    if item['id'] not in seen:
        seen.add(item['id'])
        unique_suspicious.append(item)
unique_suspicious.sort(key=lambda x: x['id'])

for item in unique_suspicious:
    print(f"\n  Q#{item['id']} [{item['label']}]")
    print(f"  Domain: {item['domain']}")
    print(f"  ZH: {item['q']}")
    print(f"  EN: {item['q_en']}")

print(f"\n  Total suspicious: {len(unique_suspicious)} questions")

# ─── 4. 低 CISSP 關鍵字覆蓋率題目 ──────────────────────────────────────
print("\n" + "=" * 70)
print("LOW CISSP RELEVANCE (no security keywords in prompt)")
print("=" * 70)

low_relevance = []
for q in questions:
    prompt = (q.get('q', '') or '') + ' ' + (q.get('a','') or '') + ' ' + (q.get('b','') or '') + ' ' + (q.get('c','') or '') + ' ' + (q.get('d','') or '')
    en_prompt = (q.get('q_en', '') or '')
    has_keyword = any(kw in prompt for kw in CISSP_KEYWORDS)
    has_en_security = any(kw in en_prompt.lower() for kw in [
        'security', 'access', 'encrypt', 'risk', 'threat', 'audit',
        'authentication', 'authorization', 'vulnerability', 'incident',
        'policy', 'integrity', 'confidential', 'availability', 'firewall',
        'malware', 'attack', 'intrusion', 'certificate', 'key', 'hash',
        'backup', 'recovery', 'forensic', 'penetration', 'compliance',
        'privacy', 'disclosure', 'control', 'monitoring', 'log',
    ])
    if not has_keyword and not has_en_security:
        low_relevance.append({
            'id': q['id'],
            'domain': q.get('domain', '?'),
            'q': q.get('q', '')[:80],
            'q_en': q.get('q_en', '')[:80],
        })

low_relevance.sort(key=lambda x: x['id'])
print(f"  Total with no CISSP keywords: {len(low_relevance)}")
for item in low_relevance[:30]:
    print(f"\n  Q#{item['id']} | {item['domain'][:30]}")
    print(f"  ZH: {item['q']}")
    print(f"  EN: {item['q_en']}")

# ─── 5. 統計摘要 ──────────────────────────────────────────────────────────
print("\n" + "=" * 70)
print("SUMMARY TABLE")
print("=" * 70)
print(f"  Total questions       : {len(questions)}")
print(f"  Suspicious patterns   : {len(unique_suspicious)}")
print(f"  Low relevance (no kw) : {len(low_relevance)}")

# Domain 明細
print(f"\n  {'Domain':<50} {'Count':>5} {'%':>6}")
print(f"  {'-'*50} {'-----':>5} {'------':>6}")
total = len(questions)
for d, n in sorted(domain_counts.items()):
    pct = n / total * 100
    print(f"  {d[:50]:<50} {n:>5} {pct:>5.1f}%")
