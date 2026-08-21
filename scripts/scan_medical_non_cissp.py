import json

questions = json.load(open('questions.json', encoding='utf-8'))

odd_keywords = ['醫療軟體', '會計軟體', 'Transactions set', '交易資料集', '競爭單位', '病歷軟體', 'EDI 837', 'EDI 835', 'UB-04', 'CMS-1500', 'ICD-10', 'CPT code']

found = []
for q in questions:
    text = (q.get('q', '') or '') + ' ' + (q.get('a','') or '') + ' ' + (q.get('b','') or '') + ' ' + (q.get('c','') or '') + ' ' + (q.get('d','') or '') + ' ' + (q.get('q_en','') or '')
    for kw in odd_keywords:
        if kw.lower() in text.lower():
            found.append((q['id'], kw, q.get('q', '')[:70]))

print(f"Found {len(found)} matches:")
for qid, kw, prompt in found:
    print(f"  Q#{qid} (kw: {kw}) -> {prompt}")
