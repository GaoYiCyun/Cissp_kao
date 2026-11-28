"""Acceptance check for handoff 10. Run from repo root: python handoff/check_10_localization.py"""
import difflib, hashlib, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "scratch/backup_handoff_10"
errors, notes = [], []
def err(m): errors.append(m)
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
ZH = ["q", "a", "b", "c", "d", "exp", "detailed_exp", "opt_a_exp", "opt_b_exp", "opt_c_exp", "opt_d_exp"]
new = {x["id"]: x for x in load(ROOT / "questions.json")}
old = {x["id"]: x for x in load(B / "questions.json")}
if set(new) != set(old): err("published id set changed")
changed_q = 0
for i, o in old.items():
    n = new.get(i)
    if not n: continue
    for k in set(o) | set(n):
        if k in ZH or k == "content_hash": continue
        if o.get(k) != n.get(k): err(f"{i}: non-Chinese field '{k}' changed")
    touched = False
    for k in ZH:
        a, b = o.get(k) or "", n.get(k) or ""
        if a == b: continue
        touched = True
        ratio = difflib.SequenceMatcher(None, a, b).ratio()
        if a and (ratio < 0.5 or not 0.6 <= len(b) / max(len(a), 1) <= 1.5):
            err(f"{i}.{k}: rewritten too heavily (similarity {ratio:.2f}, len {len(a)}->{len(b)})")
        for tok in re.findall(r"[A-Za-z][A-Za-z0-9./_-]{2,}", a):
            if tok not in b: err(f"{i}.{k}: English/technical token '{tok}' disappeared"); break
    changed_q += touched
if (B / "official_practice_tests_3rd_clean_en.json").exists():
    if (B / "official_practice_tests_3rd_clean_en.json").read_bytes() != (ROOT / "content/official_practice_tests_3rd_clean_en.json").read_bytes(): err("English source file changed")
if load(B / "questions-classic.json") != load(ROOT / "questions-classic.json"): err("classic bank changed")

def count(bank, pat):
    return sum(len(re.findall(pat, " ".join(str(x.get(k, "")) for k in ZH))) for x in bank.values() if x["source_bank"] != "classic")
STRICT = {"演演算法(重複取代)": r"演演", "SLA 應為協議": r"服務(水準|水平|等級)協定", "資資訊(重複取代)": r"資資訊|透透過|存存取",
          "代碼": r"(?<!程式)代碼", "字段": r"字段", "字元串/字符串": r"字元串|字符串", "操作系統": r"操作系統",
          "網絡": r"網絡", "軟件": r"軟件", "硬件": r"硬件", "服務器": r"服務器", "默認": r"默認", "缺省": r"缺省", "視頻": r"視頻",
          "鏈接": r"鏈接", "黑客": r"黑客", "激活": r"激活", "調試": r"調試", "層N": r"(?<!第)(?<![網資實傳應表會])層\s*[1-7一二三四五六七](?![\d層])",
          "存在…問題": r"存在.{0,10}問題", "算法(非演算法)": r"(?<!演)算法"}
SOFT = {"數據": r"數據", "用戶": r"用戶(?!端)", "信息": r"信息", "訪問": r"訪問"}
REPORT = {"協議": r"協議", "文件": r"文件", "程序": r"程序", "通過": r"通過"}
for k, p in STRICT.items():
    b, a = count(old, p), count(new, p)
    notes.append(f"{k}: {b} -> {a}")
    if a: err(f"'{k}' still appears {a} times (must be 0)")
for k, p in SOFT.items():
    b, a = count(old, p), count(new, p)
    notes.append(f"{k}: {b} -> {a}")
    if b and a > b * 0.15: err(f"'{k}' only reduced {b} -> {a} (must drop by at least 85%)")
for k, p in REPORT.items():
    notes.append(f"{k}: {count(old, p)} -> {count(new, p)} (context-dependent, report only)")
q308 = new.get(308, {})
if "層 3" in q308.get("q", "") or "存在" in q308.get("q", ""): err("308: stem still says 層 3 / 存在…問題")
print("questions with Chinese changes:", changed_q); [print("  ", n) for n in notes]
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:80]]; sys.exit(1)
print("ALL CHECKS PASSED")
