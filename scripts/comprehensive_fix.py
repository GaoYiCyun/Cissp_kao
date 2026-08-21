"""
Comprehensive terminology fix - all 4 categories.
Based on comprehensive_audit.py results.
"""
import json, re, sys, sqlite3
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path('.')
Q_FILE = ROOT / 'questions.json'
DIST_FILE = ROOT / 'dist_static' / 'questions.json'
DB_FILE = ROOT / 'data' / 'cissp.db'

questions = json.load(open(Q_FILE, encoding='utf-8'))
ALL_FIELDS = ['q', 'a', 'b', 'c', 'd', 'exp', 'detailed_exp',
              'opt_a_exp', 'opt_b_exp', 'opt_c_exp', 'opt_d_exp']

# ─────────────────────────────────────────────────────────────────────
# CATEGORY A + C: 詞彙統一修正（簡單字串替換）
# ─────────────────────────────────────────────────────────────────────
SIMPLE_REPLACEMENTS = [
    # 網路/連線
    ('帶寬',            '頻寬（Bandwidth）'),
    ('子網路遮罩',      '子網路遮罩（Subnet Mask）'),  # keep correct ones first
    ('子網掩碼',        '子網路遮罩（Subnet Mask）'),
    ('子網路',          '子網路'),         # already correct, keep
    ('子網(?!路)',       None),  # handled by regex below
    ('網關',            '閘道（Gateway）'),
    ('接入',            '連線'),
    ('鏈路',            '連結（Link）'),
    ('時延',            '延遲（Latency）'),
    ('時滯',            '延遲（Latency）'),
    ('互聯網',          '網際網路（Internet）'),
    ('因特網',          '網際網路（Internet）'),

    # 系統/硬體
    ('操作系統',        '作業系統（OS）'),
    ('文件系統',        '檔案系統（File System）'),
    ('磁盤',            '磁碟（Disk）'),
    ('硬盤',            '硬碟（Hard Disk）'),
    ('光盤',            '光碟（Optical Disc）'),
    ('U盤',             '隨身碟（USB Drive）'),
    ('打印機',          '印表機（Printer）'),

    # 程式/開發
    ('源代碼',          '原始碼（Source Code）'),
    ('源碼',            '原始碼（Source Code）'),
    ('代碼審查',        '程式碼審查（Code Review）'),
    ('代碼注入',        '程式碼注入（Code Injection）'),
    ('惡意代碼',        '惡意程式碼（Malicious Code）'),
    ('軟件開發',        '軟體開發'),
    ('軟件工程',        '軟體工程（Software Engineering）'),
    ('測試用例',        '測試案例（Test Case）'),

    # 加密/金鑰
    ('非對稱加密算法',  '非對稱加密演算法'),
    ('對稱加密算法',    '對稱式加密演算法'),
    ('加密算法',        '加密演算法'),
    ('塊加密',          '區塊加密（Block Cipher）'),
    ('分組加密',        '區塊加密（Block Cipher）'),
    ('流加密',          '串流加密（Stream Cipher）'),
    ('密鑰對',          '金鑰對（Key Pair）'),
    ('私鑰',            '私密金鑰'),
    ('公鑰',            '公開金鑰'),

    # 身分與存取
    ('賬號',            '帳號'),
    ('帳戶',            '帳號'),
    ('口令',            '密碼（Password）'),
    ('鑒別',            '身分驗證（Authentication）'),
    ('崗位',            '職位（Position）'),

    # 惡意程式/攻擊
    ('木馬程式',        '特洛伊木馬（Trojan Horse）'),  # 先做精確的
    ('特洛伊木馬',      '特洛伊木馬'),    # 不重複
    ('木馬',            '特洛伊木馬（Trojan）'),
    ('後門程式',        '後門程式（Backdoor）'),
    ('後門',            '後門程式（Backdoor）'),
    ('殭屍網絡',        '殭屍網路（Botnet）'),
    ('僵屍網絡',        '殭屍網路（Botnet）'),
    ('漏洞利用',        '弱點利用（Exploit）'),
    ('反向工程',        '逆向工程（Reverse Engineering）'),
    ('報文',            '封包（Packet）'),
    ('信道',            '通道（Channel）'),
    ('隱信道',          '隱藏通道（Covert Channel）'),
    ('白名單',          '允許清單（Allowlist）'),
    ('黑名單',          '封鎖清單（Blocklist）'),
    ('零天',            '零日（Zero-day）'),

    # 物理 -> 實體
    ('物理安全',        '實體安全（Physical Security）'),
    ('物理層',          '實體層（Physical Layer）'),
    ('物理訪問',        '實體存取（Physical Access）'),
    ('物理介質',        '實體媒體（Physical Media）'),
    ('物理媒體',        '實體媒體（Physical Media）'),
    ('物理破壞',        '實體銷毀（Physical Destruction）'),
    ('物理環境',        '實體環境（Physical Environment）'),
    ('物理控制',        '實體控制（Physical Control）'),
    ('物理威脅',        '實體威脅（Physical Threat）'),
    ('物理位置',        '實體位置（Physical Location）'),
    ('物理地址',        '實體位址（Physical Address / MAC）'),
    ('物理',            '實體'),

    # 計算機 -> 電腦
    ('計算機',          '電腦（Computer）'),

    # 應急 -> 緊急應變
    ('應急計劃',        '緊急應變計畫（Emergency Response Plan）'),
    ('應急響應',        '緊急應變（Emergency Response）'),
    ('應急',            '緊急應變'),

    # 災難恢復
    ('災難恢復計劃',    '災難復原計畫（DRP）'),
    ('災難恢復',        '災難復原（Disaster Recovery）'),
    ('業務恢復',        '業務復原（Business Recovery）'),

    # 其他
    ('上網',            '連線至網際網路'),
    ('載體',            '媒介（Carrier）'),
    ('許可',            '權限（Permission）'),
    ('管控',            '管理控管'),

    # 書名引用清除（保留概念，移除書名）
    ('（Shon Harris CISSP All-in-one）', ''),
    ('（Shon Harris CISSP All-in-One）', ''),
    ('（Ronald Krutz CISSP PREP Guide Gold Edition）', ''),
    ('（CISSP PREP Guide Gold Edition）', ''),
    ('（All-in-one）', ''),
    ('（All-in-One）', ''),
    ('（Gold Edition）', ''),
]

def apply_simple(text: str) -> str:
    if not text:
        return text
    for old, new in SIMPLE_REPLACEMENTS:
        if new is None:
            continue
        text = text.replace(old, new)
    return text

# ─────────────────────────────────────────────────────────────────────
# CATEGORY B: 移除書名引用（正則）
# ─────────────────────────────────────────────────────────────────────
CITATION_PATTERNS = [
    # 移除書名和頁碼引用（不影響答題內容的尾注）
    (r'\s*[\(（]?Shon Harris[^）)]*[\)）]?', ''),
    (r'\s*[\(（]?Ronald Krutz[^）)]*[\)）]?', ''),
    (r'\s*[\(（]?CISSP PREP Guide[^）)]*[\)）]?', ''),
    (r'\s*All-in-[Oo]ne[^。）)，,\s]*', ''),
    (r'\s*Gold Edition[^。）)，,\s]*', ''),
]

def apply_citation_removal(text: str) -> str:
    if not text:
        return text
    for pattern, replacement in CITATION_PATTERNS:
        text = re.sub(pattern, replacement, text)
    return text

# ─────────────────────────────────────────────────────────────────────
# CATEGORY D: 正則替換不自然直譯
# ─────────────────────────────────────────────────────────────────────
REGEX_REPLACEMENTS = [
    # 子網 -> 子網路
    (r'子網(?!路|遮罩)', '子網路'),
    # 生命週期統一標示
    (r'生命?週期(?!（)', '生命週期（Lifecycle）'),
    # 未授權存取
    (r'非法(?:的)?存取', '未授權存取（Unauthorized Access）'),
    # 殺掉/殺死程序
    (r'殺[掉死](?:該)?程序', '終止程序（Kill Process）'),
    # 私鑰/公鑰 後面沒跟（標注）的情況
    (r'私密金鑰(?!（)', '私密金鑰（Private Key）'),
    (r'公開金鑰(?!（)', '公開金鑰（Public Key）'),
    # 後門程式（Backdoor）（Backdoor）去重
    (r'後門程式（Backdoor）(?:（Backdoor）)+', '後門程式（Backdoor）'),
    # 特洛伊木馬（Trojan）（Trojan Horse）去重
    (r'特洛伊木馬（Trojan）(?:\s*\(Trojan\))?', '特洛伊木馬（Trojan）'),
    # 逆向工程
    (r'反向工程(?!（)', '逆向工程（Reverse Engineering）'),
]

def apply_regex(text: str) -> str:
    if not text:
        return text
    for pattern, replacement in REGEX_REPLACEMENTS:
        text = re.sub(pattern, replacement, text)
    return text

def apply_all(text: str) -> str:
    text = apply_simple(text)
    text = apply_citation_removal(text)
    text = apply_regex(text)
    # Clean up double spaces
    text = re.sub(r'  +', ' ', text)
    return text.strip()

print(f"Processing {len(questions)} questions...")
changed = 0
for item in questions:
    dirty = False
    for field in ALL_FIELDS:
        original = item.get(field) or ''
        if original:
            refined = apply_all(original)
            if refined != original:
                item[field] = refined
                dirty = True
    if dirty:
        changed += 1

print(f"Refined {changed} questions.")

for path in [Q_FILE, DIST_FILE]:
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)
    print(f"Saved {path}")

# Update SQLite DB
if DB_FILE.exists():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT id, prompt_zh, option_a_zh, option_b_zh, option_c_zh, option_d_zh,
               explanation_zh, detailed_explanation_zh,
               option_a_explanation_zh, option_b_explanation_zh,
               option_c_explanation_zh, option_d_explanation_zh
        FROM practice_questions
    """)
    rows = cur.fetchall()
    db_changed = 0
    for row in rows:
        qid = row[0]
        fields = list(row[1:])
        new_fields = [apply_all(f) if isinstance(f, str) else (f or '') for f in fields]
        if new_fields != fields:
            cur.execute("""
                UPDATE practice_questions
                SET prompt_zh=?, option_a_zh=?, option_b_zh=?, option_c_zh=?, option_d_zh=?,
                    explanation_zh=?, detailed_explanation_zh=?,
                    option_a_explanation_zh=?, option_b_explanation_zh=?,
                    option_c_explanation_zh=?, option_d_explanation_zh=?
                WHERE id=?
            """, (*new_fields, qid))
            db_changed += 1
    conn.commit()
    conn.close()
    print(f"DB: {db_changed} rows updated")

# Quick verification
all_text = json.dumps(questions, ensure_ascii=False)
checks = [
    ('物理(?!學|理|化)', '應為「實體」'),
    ('操作系統', '應為「作業系統」'),
    ('源代碼|源碼(?!（)', '應為「原始碼」'),
    ('木馬(?!程式|（)', '應為「特洛伊木馬」'),
    ('後門(?!程式|（)', '已修正'),
    ('流加密', '應為「串流加密」'),
    ('塊加密', '應為「區塊加密」'),
    ('互聯網', '應為「網際網路」'),
    ('計算機', '應為「電腦」'),
]
print("\n--- Verification ---")
for pattern, note in checks:
    count = len(re.findall(pattern, all_text))
    status = 'OK' if count == 0 else f'REMAINING: {count}'
    print(f"  {status:30s} [{pattern}] {note}")
