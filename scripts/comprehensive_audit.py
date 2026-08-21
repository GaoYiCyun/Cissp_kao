"""
全面深度翻譯品質審查：
1. 殘留簡中詞彙（更廣泛）
2. CISSP 特定術語一致性
3. 不自然中文表達模式
4. 書名引用殘留
5. 中英混雜問題
6. 奇怪的直譯模式
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
questions = json.load(open('questions.json', encoding='utf-8'))
ALL_FIELDS = ['q', 'a', 'b', 'c', 'd', 'exp', 'detailed_exp',
              'opt_a_exp', 'opt_b_exp', 'opt_c_exp', 'opt_d_exp']

def get_all_text(q):
    return '\n'.join(q.get(f,'') or '' for f in ALL_FIELDS)

def get_prompt_and_opts(q):
    return '\n'.join(q.get(f,'') or '' for f in ['q','a','b','c','d'])

results = defaultdict(list)

# ═══════════════════════════════════════════════════════════════════
# CATEGORY A: 殘留簡中/非標準用詞
# ═══════════════════════════════════════════════════════════════════
SIMPLIFIED_TERMS = {
    # 網路/通訊
    '接入':         '→ 應為「連線」或「存取」',
    '鏈路':         '→ 應為「連結（Link）」',
    '下載':         '→ 通常正確',
    '上傳':         '→ 通常正確',
    '帶寬':         '→ 應為「頻寬（Bandwidth）」',
    '頻段':         '→ 視上下文，若指頻寬範圍應為「頻段（Band）」',
    '時延':         '→ 應為「延遲（Latency）」',
    '時滯':         '→ 應為「延遲（Latency）」',

    # 安全/攻擊
    '漏洞利用':     '→ 應為「弱點利用（Exploit）」',
    '惡意代碼':     '→ 應為「惡意程式碼（Malicious Code）」',
    '木馬':         '→ 應為「特洛伊木馬（Trojan Horse）」',
    '後門':         '→ 應為「後門程式（Backdoor）」',
    '殭屍網絡':     '→ 應為「殭屍網路（Botnet）」',
    '僵屍網絡':     '→ 應為「殭屍網路（Botnet）」',
    '殭屍網路':     '→ 通常正確（Botnet）',
    '釣魚網站':     '→ 應為「釣魚網頁（Phishing Site）」',

    # 密碼學
    '非對稱加密算法':   '→ 應為「非對稱加密演算法」',
    '對稱加密算法':     '→ 應為「對稱式加密演算法」',
    '加密算法':         '→ 應為「加密演算法」',
    '非對稱密碼算法':   '→ 應為「非對稱密碼演算法」',
    '塊加密':       '→ 應為「區塊加密（Block Cipher）」',
    '流加密':       '→ 應為「串流加密（Stream Cipher）」',
    '密文':         '→ 通常正確（Ciphertext）',
    '明文':         '→ 通常正確（Plaintext）',
    '密鑰對':       '→ 應為「金鑰對（Key Pair）」',
    '私鑰':         '→ 建議「私密金鑰（Private Key）」',
    '公鑰':         '→ 建議「公開金鑰（Public Key）」',

    # 系統/架構
    '操作系統':     '→ 應為「作業系統（OS）」',
    '文件系統':     '→ 應為「檔案系統（File System）」',
    '根目錄':       '→ 通常正確',
    '子網':         '→ 應為「子網路（Subnet）」',
    '子網掩碼':     '→ 應為「子網路遮罩（Subnet Mask）」',
    '網關':         '→ 應為「閘道（Gateway）」',
    '路由表':       '→ 通常正確（Routing Table）',
    '宿主機':       '→ 應為「主機（Host）」',

    # 身分與存取
    '權限':         '→ 通常正確，但「存取權限」更精確',
    '許可':         '→ 應為「許可（Permission）」或「授權」',
    '賬號':         '→ 應為「帳號（Account）」',
    '帳戶':         '→ 建議「帳號（Account）」',
    '口令':         '→ 應為「密碼（Password）」',
    '鑒別':         '→ 應為「驗證（Authentication）」',
    '鑒权':         '→ 應為「授權（Authorization）」',

    # 組織/流程
    '公司':         '→ 通常正確，但 CISSP 情境「組織（Organization）」更準確',
    '部門':         '→ 通常正確',
    '崗位':         '→ 應為「職位（Position）」',
    '崗':           '→ 應為「職位」',
    '薪水':         '→ 通常正確',
    '員工':         '→ 通常正確',
    '離職':         '→ 通常正確（Termination）',

    # 事件/災難
    '事件響應':     '→ 應為「事件應變（Incident Response）」',
    '應急':         '→ 應為「緊急應變（Emergency Response）」',
    '應急計劃':     '→ 應為「緊急應變計畫（Emergency Response Plan）」',
    '災難恢復':     '→ 應為「災難復原（Disaster Recovery）」',
    '業務恢復':     '→ 應為「業務復原（Business Recovery）」',

    # 開發/測試
    '軟件開發':     '→ 應為「軟體開發（Software Development）」',
    '軟件工程':     '→ 應為「軟體工程（Software Engineering）」',
    '測試用例':     '→ 應為「測試案例（Test Case）」',
    '代碼審查':     '→ 應為「程式碼審查（Code Review）」',
    '源代碼':       '→ 應為「原始碼（Source Code）」',
    '源碼':         '→ 應為「原始碼（Source Code）」',
    '代碼注入':     '→ 應為「程式碼注入（Code Injection）」',
    '注入攻擊':     '→ 通常正確',

    # 物理安全
    '物理安全':     '→ 應為「實體安全（Physical Security）」',
    '物理訪問':     '→ 應為「實體存取（Physical Access）」',
    '物理層':       '→ 應為「實體層（Physical Layer）」',
    '物理介質':     '→ 應為「實體媒體（Physical Media）」',
    '物理':         '→ 應為「實體（Physical）」',
    '載體':         '→ 應為「媒體（Media）」或「載波（Carrier）」',

    # 其他常見問題
    '垃圾郵件':     '→ 通常正確（Spam）',
    '文檔':         '→ 應為「文件（Document）」',
    '文件':         '→ 通常正確（File / Document）',
    '記錄':         '→ 通常正確（Record）',
    '日誌':         '→ 通常正確（Log）',
    '防盜':         '→ 通常正確',
    '追蹤':         '→ 通常正確（Tracking）',
    '評估':         '→ 通常正確（Assessment）',
    '風險評估':     '→ 通常正確（Risk Assessment）',
    '管控':         '→ 應為「管理控制（Management Control）」或「控管」',
    '把控':         '→ 應為「管控」或「掌控」',
    '執行':         '→ 通常正確（Execute / Implement）',
    '實施':         '→ 通常正確（Implement）',
    '防范':         '→ 應為「防範」',
    '缺乏':         '→ 通常正確',
    '缺陷':         '→ 通常正確（Defect）',
    '缺點':         '→ 通常正確（Weakness / Drawback）',
    '效益':         '→ 通常正確（Benefit / Effectiveness）',
    '效率':         '→ 通常正確（Efficiency）',
    '信任':         '→ 通常正確（Trust）',
    '受信任':       '→ 通常正確（Trusted）',
}

# Only flag actually problematic ones (not the "通常正確" ones)
PROBLEM_TERMS = {k: v for k, v in SIMPLIFIED_TERMS.items() if '通常正確' not in v}

print("=" * 70)
print("CATEGORY A: 殘留非標準用詞")
print("=" * 70)
cat_a_total = 0
for term, guidance in sorted(PROBLEM_TERMS.items()):
    pattern = re.compile(re.escape(term))
    matches = [(q['id'], q.get('q','')[:55]) for q in questions if pattern.search(get_all_text(q))]
    if matches:
        cat_a_total += len(matches)
        print(f"\n  [{term}] {guidance}")
        print(f"  Found {len(matches)} Qs: {[m[0] for m in matches[:8]]}")

print(f"\n  >> Category A Total: {cat_a_total} instances")

# ═══════════════════════════════════════════════════════════════════
# CATEGORY B: 書名/出版商引用殘留
# ═══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("CATEGORY B: 書名/出版商/頁碼引用殘留")
print("=" * 70)
CITATION_PATTERNS = [
    r'Shon Harris',
    r'Ronald Krutz',
    r'CISSP PREP Guide',
    r'All-in-one',
    r'Gold Edition',
    r'pg\s*\d+',
    r'page\s*\d+',
    r'p\.\s*\d+',
    r'Chapter\s*\d+',
    r'See also',
    r'Refer to',
    r'According to',
]
cat_b_total = 0
for pat in CITATION_PATTERNS:
    regex = re.compile(pat, re.IGNORECASE)
    matches = [(q['id'], q.get('q','')[:55]) for q in questions if regex.search(get_all_text(q))]
    if matches:
        cat_b_total += len(matches)
        print(f"\n  Pattern [{pat}]: {len(matches)} questions: {[m[0] for m in matches[:6]]}")
print(f"\n  >> Category B Total: {cat_b_total} instances")

# ═══════════════════════════════════════════════════════════════════
# CATEGORY C: CISSP 專用術語一致性
# ═══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("CATEGORY C: CISSP 術語不一致（應統一用法）")
print("=" * 70)
CISSP_TERMS = {
    '私密金鑰|私鑰|Private Key': ('私密金鑰', [r'私鑰(?!（)', r'私密金鑰']),
    '公開金鑰|公鑰|Public Key': ('公開金鑰', [r'公鑰(?!（)', r'公開金鑰']),
    '作業系統': ('作業系統（OS）', [r'操作系統', r'作業系統']),
    '實體安全': ('實體安全（Physical Security）', [r'物理安全', r'實體安全']),
    '實體': ('實體（Physical）', [r'物理(?!破壞|層|媒體|存取)', r'實體']),
    '子網路': ('子網路（Subnet）', [r'子網(?!路)', r'子網路']),
    '閘道': ('閘道（Gateway）', [r'網關', r'閘道']),
    '檔案系統': ('檔案系統（File System）', [r'文件系統', r'檔案系統']),
    '原始碼': ('原始碼（Source Code）', [r'源代碼|源碼', r'原始碼']),
    '頻寬': ('頻寬（Bandwidth）', [r'帶寬', r'頻寬']),
    '帳號': ('帳號（Account）', [r'賬號|帳戶', r'帳號']),
    '密碼': ('密碼（Password）', [r'口令', r'密碼']),
    '災難復原': ('災難復原（Disaster Recovery）', [r'災難恢復', r'災難復原']),
    '緊急應變': ('緊急應變計畫', [r'應急計劃|應急響應', r'緊急應變']),
    '軟體開發': ('軟體開發（SDLC）', [r'軟件開發', r'軟體開發']),
    '串流加密': ('串流加密（Stream Cipher）', [r'流加密', r'串流加密']),
    '區塊加密': ('區塊加密（Block Cipher）', [r'塊加密|分組加密', r'區塊加密']),
}
cat_c_total = 0
for label, (correct, patterns) in CISSP_TERMS.items():
    old_patterns = patterns[:-1]  # 舊用法
    bad_matches = []
    for pat in old_patterns:
        for q in questions:
            if re.search(pat, get_all_text(q)):
                bad_matches.append(q['id'])
    bad_matches = list(set(bad_matches))
    if bad_matches:
        cat_c_total += len(bad_matches)
        print(f"\n  [{label}] -> 應統一為「{correct}」")
        print(f"  {len(bad_matches)} questions: {bad_matches[:8]}")
print(f"\n  >> Category C Total: {cat_c_total} instances")

# ═══════════════════════════════════════════════════════════════════
# CATEGORY D: 奇怪的直譯/不自然表達
# ═══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("CATEGORY D: 不自然直譯表達")
print("=" * 70)
AWKWARD = {
    r'關閉.*電源':      '→ 可能是 Power Off，建議「關閉電源」或「斷電」',
    r'打開.*電源':      '→ 可能是 Power On，建議「開啟電源」',
    r'執行.{0,5}滲透':  '→ 確認「執行滲透測試」，語序是否正確',
    r'做.{0,5}備份':    '→ 建議「建立備份」或「執行備份」',
    r'做.{0,5}稽核':    '→ 建議「執行稽核」',
    r'做.{0,5}測試':    '→ 建議「執行測試」',
    r'被.*攻破':        '→ 建議「遭到攻擊並入侵」',
    r'非法.*存取':      '→ 建議「未授權存取（Unauthorized Access）」',
    r'強制.*訪問':      '→ 應為「強制存取控制（MAC）」',
    r'殺死.*程序':      '→ 應為「終止程序（Kill Process）」',
    r'殺掉.*程序':      '→ 應為「終止程序（Kill Process）」',
    r'掃描.*端口':      '→ 建議「連接埠掃描（Port Scan）」',
    r'反向.*工程':      '→ 應為「逆向工程（Reverse Engineering）」',
    r'反向工程':        '→ 應為「逆向工程（Reverse Engineering）」',
    r'報文':            '→ 應為「封包（Packet）」或「訊息（Message）」',
    r'分組':            '→ 應為「封包（Packet）」（在網路語境下）',
    r'主動.*防御':      '→ 應為「主動防禦（Active Defense）」',
    r'被動.*防御':      '→ 應為「被動防禦（Passive Defense）」',
    r'信道':            '→ 應為「通道（Channel）」',
    r'隱信道':          '→ 應為「隱藏通道（Covert Channel）」',
    r'隱蔽通道':        '→ 通常正確（Covert Channel）',
    r'搭線':            '→ 應為「搭線竊聽（Wiretapping）」',
    r'竊聽.*搭線':      '→ 應為「搭線竊聽（Wiretapping）」',
    r'計算機':          '→ 應為「電腦（Computer）」或「計算機」（視上下文）',
    r'上網':            '→ 應為「連線至網際網路」',
    r'互聯網':          '→ 應為「網際網路（Internet）」',
    r'因特網':          '→ 應為「網際網路（Internet）」',
    r'磁盤':            '→ 應為「磁碟（Disk）」',
    r'硬盤':            '→ 應為「硬碟（Hard Disk）」',
    r'光盤':            '→ 應為「光碟（Optical Disc）」',
    r'U盤':             '→ 應為「隨身碟（USB Drive）」',
    r'隨身碟':          '→ 通常正確（USB Drive）',
    r'打印機':          '→ 應為「印表機（Printer）」',
    r'顯示器':          '→ 通常正確（Monitor / Display）',
    r'鍵盤操作':        '→ 確認是否指 Keyboard Attack，若是應標示清楚',
    r'生命?週期':       '→ 建議標準化為「生命週期（Lifecycle）」',
    r'后門':            '→ 應為「後門（Backdoor）」',
    r'後門程式':        '→ 通常正確（Backdoor）',
    r'蜜罐':            '→ 通常正確（Honeypot）',
    r'蜜網':            '→ 應為「蜜網（Honeynet）」',
    r'白名單':          '→ 應為「允許清單（Allowlist / Whitelist）」',
    r'黑名單':          '→ 應為「封鎖清單（Blocklist / Blacklist）」',
    r'零日':            '→ 通常正確（Zero-day）',
    r'零天':            '→ 應為「零日（Zero-day）」',
}

cat_d_total = 0
for pattern, guidance in AWKWARD.items():
    if '通常正確' in guidance:
        continue
    regex = re.compile(pattern)
    matches = [(q['id'], q.get('q','')[:55]) for q in questions if regex.search(get_all_text(q))]
    if matches:
        cat_d_total += len(matches)
        print(f"\n  /{pattern}/ {guidance}")
        print(f"  Found {len(matches)} Qs: {[m[0] for m in matches[:6]]}")
print(f"\n  >> Category D Total: {cat_d_total} instances")

# Summary
print("\n" + "=" * 70)
print("GRAND SUMMARY")
print("=" * 70)
print(f"  A (非標準用詞):   {cat_a_total} instances")
print(f"  B (書名引用殘留): {cat_b_total} instances")
print(f"  C (術語不一致):   {cat_c_total} instances")
print(f"  D (不自然直譯):   {cat_d_total} instances")
print(f"  TOTAL:            {cat_a_total+cat_b_total+cat_c_total+cat_d_total} instances")
