import json, re

questions = json.load(open('questions.json', encoding='utf-8'))

SUSPICIOUS_PATTERNS = [
    (r'醫療軟體|會計軟體|醫療記錄系統', '醫療/會計具體操作'),
    (r'差距分析.*(?:醫療|會計|軟體)', '業務差距分析'),
    (r'資料集的差距分析', '資料差距分析（非安全）'),
    (r'法定主管機關報告', '法規遵循上報（可能是非CISSP）'),
    (r'財務報表(?!.*(?:存取|權限|角色|授權|安全|機密))', '純財務報表'),
    (r'資產負債表', '財務術語'),
    (r'會計準則', '會計準則'),
    (r'服務台(?!.*(?:安全|存取|政策|驗證))', 'IT服務台'),
    (r'薪資結構', '薪資HR'),
    (r'績效考核(?!.*(?:安全|存取))', '績效考核HR'),
]

found = []
for q in questions:
    text = (q.get('q', '') or '') + ' ' + (q.get('a','') or '') + ' ' + (q.get('b','') or '') + ' ' + (q.get('c','') or '') + ' ' + (q.get('d','') or '')
    for pat, label in SUSPICIOUS_PATTERNS:
        if re.search(pat, text):
            found.append((q, label))
            break

print(f"Found {len(found)} suspicious questions:\n")
for q, label in found:
    print(f"=== Q#{q['id']} [{label}] ===")
    print(f"Domain: {q.get('domain')}")
    print(f"ZH: {q.get('q')}")
    print(f"EN: {q.get('q_en')}")
    print(f"Options: A={q.get('a')} | B={q.get('b')} | C={q.get('c')} | D={q.get('d')}")
    print(f"Ans: {q.get('ans')}")
    print(f"Detailed Exp: {q.get('detailed_exp', '')[:150]}...")
    print()
