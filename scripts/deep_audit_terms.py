"""
深度掃描 questions.json 中的問題術語翻譯，產生完整報告。
"""
import json, re, sys
from pathlib import Path
from collections import defaultdict

# Force UTF-8 output
sys.stdout.reconfigure(encoding='utf-8')

questions = json.load(open('questions.json', encoding='utf-8'))

ALL_FIELDS = ['q', 'a', 'b', 'c', 'd', 'exp', 'detailed_exp',
              'opt_a_exp', 'opt_b_exp', 'opt_c_exp', 'opt_d_exp']

def get_all_text(q):
    parts = []
    for f in ALL_FIELDS:
        v = q.get(f, '') or ''
        if v:
            parts.append(v)
    return '\n'.join(parts)

SIMPLIFIED_PATTERNS = [
    ('軟件',             '-> 應為「軟體」'),
    ('硬件',             '-> 應為「硬體」'),
    ('數據庫',           '-> 應為「資料庫」'),
    ('數據',             '-> 應為「資料」（技術語境）'),
    ('網絡',             '-> 應為「網路」'),
    ('鏈接',             '-> 應為「連結」'),
    ('接口',             '-> 應為「介面」'),
    ('模塊',             '-> 應為「模組」'),
    ('文件夾',           '-> 應為「資料夾」'),
    ('進程',             '-> 應為「程序（Process）」或「行程」'),
    ('線程',             '-> 應為「執行緒（Thread）」'),
    ('緩存',             '-> 應為「快取（Cache）」'),
    ('代碼',             '-> 應為「程式碼（Code）」'),
    ('字節',             '-> 應為「位元組（Byte）」'),
    ('算法',             '-> 應為「演算法（Algorithm）」'),
    ('哈希',             '-> 應為「雜湊（Hash）」'),
    ('散列',             '-> 應為「雜湊（Hash）」'),
    ('哈希值',           '-> 應為「雜湊值（Hash Value）」'),
    ('消息摘要',         '-> 應為「訊息摘要（Message Digest）」'),
    ('數字簽名',         '-> 應為「數位簽章（Digital Signature）」'),
    ('數字證書',         '-> 應為「數位憑證（Digital Certificate）」'),
    ('証書',             '-> 應為「憑證（Certificate）」'),
    ('密鑰',             '-> 應為「金鑰（Key）」'),
    ('密匙',             '-> 應為「金鑰（Key）」'),
    ('協議',             '-> 應為「通訊協定（Protocol）」或「協定」'),
    ('端口',             '-> 應為「連接埠（Port）」'),
    ('套接字',           '-> 應為「通訊端（Socket）」'),
    ('負載均衡',         '-> 應為「負載平衡（Load Balancing）」'),
    ('冗余',             '-> 應為「冗餘（Redundancy）」'),
    ('虛擬機',           '-> 應為「虛擬機器（VM）」'),
    ('鏡像',             '-> 應為「映像檔（Image）」'),
    ('補丁',             '-> 應為「修補程式（Patch）」'),
    ('惡意軟件',         '-> 應為「惡意程式（Malware）」'),
    ('勒索軟件',         '-> 應為「勒索軟體（Ransomware）」'),
    ('間諜軟件',         '-> 應為「間諜程式（Spyware）」'),
    ('廣告軟件',         '-> 應為「廣告程式（Adware）」'),
    ('社會工程',         '-> 應為「社交工程（Social Engineering）」'),
    ('身份',             '-> 應為「身分（Identity）」（台灣用法）'),
    ('審計',             '-> 應為「稽核（Audit）」'),
    ('合規',             '-> 應為「法規遵循（Compliance）」'),
    ('恢復',             '-> 應為「復原（Recovery）」'),
    ('入侵檢測',         '-> 應為「入侵偵測（IDS）」'),
    ('入侵防御',         '-> 應為「入侵預防（IPS）」'),
    ('響應',             '-> 應為「應變」或「回應（Response）」'),
    ('服務器',           '-> 應為「伺服器（Server）」'),
    ('交換機',           '-> 應為「交換器（Switch）」'),
    ('防火墻',           '-> 應為「防火牆（Firewall）」'),
    ('黑客',             '-> 應為「駭客（Hacker）」'),
    ('用戶',             '-> 應為「使用者（User）」'),
    ('登錄',             '-> 應為「登入（Login）」'),
    ('默認',             '-> 應為「預設（Default）」'),
    ('信息',             '-> 應為「資訊（Information）」'),
    ('肉雞',             '-> 應為「殭屍電腦（Bot/Zombie）」'),
]

print("=" * 70)
print("CISSP Traditional Chinese Terminology Deep Audit Report")
print("=" * 70)

found_issues = defaultdict(list)

for term, guidance in SIMPLIFIED_PATTERNS:
    regex = re.compile(re.escape(term))
    for q in questions:
        text = get_all_text(q)
        if regex.search(text):
            found_issues[term].append((q['id'], q.get('domain', ''), q.get('q', '')[:60]))

total_terms_flagged = 0
total_instances = 0
for term, guidance in SIMPLIFIED_PATTERNS:
    matches = found_issues.get(term, [])
    if matches:
        total_terms_flagged += 1
        total_instances += len(matches)
        print(f"\n[WARN] [{term}] {guidance}")
        print(f"   Found {len(matches)} questions:")
        for qid, domain, prompt in matches[:5]:
            d = domain.split(':')[0] if ':' in domain else domain
            print(f"   Q#{qid} ({d}): {prompt}")
        if len(matches) > 5:
            print(f"   ... and {len(matches)-5} more")

print(f"\n{'='*70}")
print(f"SUMMARY: {total_terms_flagged} distinct problem terms, {total_instances} total instances")
print(f"{'='*70}")
