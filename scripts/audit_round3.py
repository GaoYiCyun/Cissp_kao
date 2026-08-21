"""
第三輪精細術語品質審查：
1. 前兩輪修正後的雙重括號/重複標注
2. 新引入的不自然表達
3. 更細緻的台灣資安繁中用法
4. 防禦/防御、遠端/遠程 等正體字詞
5. CISSP 特定概念的一致性
6. 剩餘未處理的邊緣案例
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
questions = json.load(open('questions.json', encoding='utf-8'))
ALL_FIELDS = ['q', 'a', 'b', 'c', 'd', 'exp', 'detailed_exp',
              'opt_a_exp', 'opt_b_exp', 'opt_c_exp', 'opt_d_exp']

def get_text(q):
    return '\n'.join(q.get(f, '') or '' for f in ALL_FIELDS)

all_text_full = json.dumps(questions, ensure_ascii=False)
print("Total questions:", len(questions))
print("Total text size:", len(all_text_full), "chars\n")

# ═══════════════════════════════════════════════════════════════════
# 1. 雙重/重複括號注釋 （前兩輪修正後副作用）
# ═══════════════════════════════════════════════════════════════════
print("="*60)
print("1. 重複括號/注釋")
print("="*60)
dup_patterns = [
    '（Block Cipher）（Block Cipher）',
    '（Backdoor）（Backdoor）',
    '（Gateway）（Gateway）',
    '（Packet）（Packet）',
    '（Physical）（Physical）',
    '（Subnet）（Subnet）',
    '（Allowlist）（Allowlist）',
    '（Blocklist）（Blocklist）',
    '（Process）（Process）',
    '（Thread）（Thread）',
    '（Computer）（Computer）',
    '連接埠（Port）（Port）',
    '演算法（Algorithm）（Algorithm）',
    '私密金鑰（Private Key）（Private Key）',
    '公開金鑰（Public Key）（Public Key）',
    '閘道（Gateway）（Gateway）',
    '頻寬（Bandwidth）（Bandwidth）',
    '子網路（Subnet）（Subnet）',
    '法規遵循（Compliance）（Compliance）',
    '演算法（Algorithm）（Algorithm）',
    '實體（Physical）（Physical）',
    '後門程式（Backdoor）程式',
    '特洛伊木馬（Trojan）程式',
]
dup_found = 0
for pat in dup_patterns:
    matches = [(q['id'], q.get('q','')[:40]) for q in questions if pat in get_text(q)]
    if matches:
        dup_found += len(matches)
        print(f"  [{pat[:60]}]: {len(matches)} Qs -> {[m[0] for m in matches[:6]]}")
if dup_found == 0:
    print("  OK - no duplicate annotations found")

# ═══════════════════════════════════════════════════════════════════
# 2. 正體中文用字錯誤（繁簡混用）
# ═══════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("2. 正體中文用字錯誤（應為繁體）")
print("="*60)
TRAD_CHAR_FIXES = {
    '防御':     '防禦（Defend）',
    '遠程':     '遠端（Remote）',
    '歴史':     '歷史（History）',
    '彈性':     '彈性',  # 正確的，但確認
    '扩展':     '擴展',
    '扩充':     '擴充',
    '応变':     '應變',
    '応急':     '應急',
    '伪造':     '偽造',
    '这个':     '這個',
    '这种':     '這種',
    '这样':     '這樣',
    '这里':     '這裡',
    '这些':     '這些',
    '那个':     '那個',
    '然后':     '然後',
    '虽然':     '雖然',
    '还是':     '還是',
    '还有':     '還有',
    '也就是说': '也就是說',
    '总结':     '總結',
    '总体':     '整體',
    '实际':     '實際',
    '实现':     '實現（Implement）',
    '实例':     '實例',
    '实体':     '實體',  # 已統一
    '综合':     '綜合',
    '独立':     '獨立',
    '监控':     '監控（Monitoring）',
    '监测':     '監測（Detection）',
    '监视':     '監視（Surveillance）',
    '电子':     '電子（Electronic）',
    '纸质':     '紙本',
    '线上':     '線上（Online）',
    '线下':     '線下（Offline）',
    '拡大':     '擴大',
    '记录':     '記錄',
    '输出':     '輸出（Output）',
    '输入':     '輸入（Input）',
    '响应时间': '回應時間（Response Time）',
    '联系':     '聯繫（Contact）',
    '联络':     '聯絡（Contact）',
    '权威':     '權威（Authority）',
}
trad_found = 0
for term, correct in TRAD_CHAR_FIXES.items():
    if '正確' in correct or correct == term:
        continue
    matches = [(q['id'],) for q in questions if term in get_text(q)]
    if matches:
        trad_found += len(matches)
        print(f"  [{term}] -> 應為「{correct}」: {len(matches)} Qs -> {[m[0] for m in matches[:6]]}")
if trad_found == 0:
    print("  OK - no traditional character issues found")

# ═══════════════════════════════════════════════════════════════════
# 3. CISSP 更精細術語一致性
# ═══════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("3. CISSP 精細術語一致性")
print("="*60)
PRECISE_TERMS = {
    '遠端': ('遠端（Remote）', [r'遠程(?!備份|存取|桌面)']),
    '驗證': ('身分驗證（Authentication）', [r'鑒別(?!身分)', r'鑒权']),
    '端點': ('端點（Endpoint）', [r'終端(?!機|設備)', r'端點']),
    '連接埠': ('連接埠（Port）', [r'端口', r'連接埠']),
    '封包': ('封包（Packet）', [r'報文', r'封包']),
    '正體字': ('數位（Digital）', [r'數字(?!化|證書|簽名|簽章|憑證)(?=[^0-9])']),
    '實體': ('實體（Physical）', [r'物理(?!學|化|定律)']),
    '弱點': ('弱點（Vulnerability）', [r'脆弱[性點]']),
    '憑證': ('憑證（Certificate）', [r'证书', r'証書', r'證書']),
    '稽核': ('稽核（Audit）', [r'審計', r'稽查']),
    '逆向': ('逆向工程（Reverse Engineering）', [r'反向工程']),
    '閘道': ('閘道（Gateway）', [r'網關']),
    '隱藏通道': ('隱藏通道（Covert Channel）', [r'隱信道', r'秘密通道']),
    '允許清單': ('允許清單（Allowlist）', [r'白名單']),
    '封鎖清單': ('封鎖清單（Blocklist）', [r'黑名單']),
    '主從架構': ('主從架構（Client-Server）', [r'C/S架構', r'客户端?服務器']),
    '拒絕服務': ('拒絕服務攻擊（DoS）', [r'拒絕服務(?!攻擊)', r'阻斷服務(?!攻擊)']),
    '入侵偵測': ('入侵偵測（IDS）', [r'入侵檢測', r'入侵偵測']),
    '事件應變': ('事件應變（Incident Response）', [r'事件響應', r'事件應變']),
}
precise_found = 0
for label, (correct, pats) in PRECISE_TERMS.items():
    bad_pats = pats[:-1]
    ids = set()
    for pat in bad_pats:
        for q in questions:
            if re.search(pat, get_text(q)):
                ids.add(q['id'])
    if ids:
        precise_found += len(ids)
        print(f"  [{label}] -> 應為「{correct}」: {len(ids)} Qs -> {sorted(ids)[:8]}")
if precise_found == 0:
    print("  OK - all CISSP terms are consistent")

# ═══════════════════════════════════════════════════════════════════
# 4. 前兩輪修正引入的新問題（副作用檢查）
# ═══════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("4. 修正副作用/新引入問題")
print("="*60)
SIDE_EFFECTS = [
    (r'管理控管', '→「管理控管」很累贅，建議「管控」或「管理控制」'),
    (r'媒介（Carrier）', '→「Carrier」在密碼學指「載體」；在電信指「載波」；應視上下文'),
    (r'連線至網際網路', '→「連線至網際網路」替換「上網」可能過於正式，視語境可用「上網」'),
    (r'一般鍵盤操作／邏輯存取還原（Keyboard attack）', '→ 太長，建議簡化為「常規鍵盤操作還原（Keyboard Attack）」'),
    (r'實驗室進階取證還原（Laboratory attack）', '→ 太長，建議簡化'),
    (r'實體銷毀（Physical Destruction）', '→ 確認：是「實體銷毀」還是「物理銷毀」較常用'),
    (r'私密金鑰（Private Key）（Private Key）', '→ 重複標注'),
    (r'公開金鑰（Public Key）（Public Key）', '→ 重複標注'),
    (r'行程（Process）', '→「行程（Process）」在台灣 IT 圈有時也用「程序（Process）」，視文件而定'),
    (r'閘道（Gateway）（Gateway）', '→ 重複標注'),
    (r'緊急應變（Emergency Response）（Emergency Response）', '→ 重複'),
    (r'允許清單（Allowlist）\s*\/\s*白名單', '→ 可統一用「允許清單（Allowlist）」'),
    (r'封鎖清單（Blocklist）\s*\/\s*黑名單', '→ 可統一用「封鎖清單（Blocklist）」'),
    (r'法規遵循（Compliance）（Compliance）', '→ 重複標注'),
    (r'演算法（Algorithm）（Algorithm）', '→ 重複標注'),
    (r'特洛伊木馬（Trojan）程式', '→ 應為「特洛伊木馬程式（Trojan）」'),
    (r'後門程式（Backdoor）程式', '→ 重複「程式」'),
    (r'資料淨化（Sanitization）（Sanitization）', '→ 重複標注'),
    (r'清除病毒（Disinfect）（Disinfect）', '→ 重複標注'),
    (r'頻寬（Bandwidth）（Bandwidth）', '→ 重複標注'),
    (r'子網路（Subnet）（Subnet）', '→ 重複標注'),
    (r'印表機（Printer）', '→ OK'),
]
side_found = 0
for pattern, guidance in SIDE_EFFECTS:
    if '→ OK' in guidance:
        continue
    matches = [(q['id'],) for q in questions if re.search(pattern, get_text(q))]
    if matches:
        side_found += len(matches)
        print(f"  /{pattern[:60]}/ {guidance}")
        print(f"  -> {len(matches)} Qs: {[m[0] for m in matches[:6]]}")
if side_found == 0:
    print("  OK - no side effects from previous fixes")

# ═══════════════════════════════════════════════════════════════════
# 5. 全域一致性快速統計
# ═══════════════════════════════════════════════════════════════════
print("\n" + "="*60)
print("5. 全域一致性快速統計")
print("="*60)
checks = [
    ('物理', '實體'),
    ('操作系統', '作業系統'),
    ('互聯網', '網際網路'),
    ('計算機', '電腦'),
    ('服務器', '伺服器'),
    ('交換機', '交換器'),
    ('補丁', '修補程式'),
    ('社會工程', '社交工程'),
    ('身份', '身分'),
    ('審計', '稽核'),
    ('默認', '預設'),
    ('用戶', '使用者'),
    ('登錄', '登入'),
    ('密鑰', '金鑰'),
    ('黑客', '駭客'),
    ('防火墻', '防火牆'),
    ('數字簽名', '數位簽章'),
    ('惡意軟件', '惡意程式'),
    ('勒索軟件', '勒索軟體'),
    ('網關', '閘道'),
    ('入侵檢測', '入侵偵測'),
    ('事件響應', '事件應變'),
    ('算法', '演算法'),  # 注意「算法」在「演算法」裡也有，需精確比對
    ('散列|哈希(?!值)', '雜湊'),
    ('木馬(?!程式|（)', '特洛伊木馬'),
    ('反向工程', '逆向工程'),
    ('白名單', '允許清單'),
    ('黑名單', '封鎖清單'),
    ('源代碼|源碼(?!（)', '原始碼'),
    ('塊加密', '區塊加密'),
    ('流加密', '串流加密'),
]
print(f"  {'舊詞':<20} {'新詞':<20} {'殘留數'}")
print(f"  {'-'*20} {'-'*20} {'------'}")
all_ok = True
for old, new in checks:
    count = len(re.findall(old, all_text_full))
    if old == '算法':
        count = len(re.findall(r'(?<!演)算法', all_text_full))
    status = 'OK' if count == 0 else f'WARN: {count}'
    if count > 0:
        all_ok = False
    print(f"  {old:<20} {new:<20} {status}")
if all_ok:
    print("\n  All terms are fully standardized!")
