"""Acceptance check for handoff 13. Run from repo root: python handoff/check_13_classic.py"""
import difflib, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "scratch/backup_handoff_13/classic_honghu_questions.json"
errors = []
def err(m): errors.append(m)
ZH = ["q", "a", "b", "c", "d", "exp", "detailed_exp", "opt_a_exp", "opt_b_exp", "opt_c_exp", "opt_d_exp"]
new = {x["id"]: x for x in json.loads((ROOT / "content/classic_honghu_questions.json").read_text(encoding="utf-8"))}
old = {x["id"]: x for x in json.loads(B.read_text(encoding="utf-8"))}
if list(new) != list(old): err("question ids or order changed")
changed = 0
for i, o in old.items():
    n = new.get(i, {})
    for k in set(o) | set(n):
        if k not in ZH and o.get(k) != n.get(k): err(f"{i}: non-Chinese field '{k}' changed")
    for k in ZH:
        a, b = str(o.get(k) or ""), str(n.get(k) or "")
        if a == b: continue
        changed += 1
        if i == 1108 and k == "exp": continue
        r = difflib.SequenceMatcher(None, a, b).ratio()
        if r < 0.6 or not 0.7 <= len(b) / max(len(a), 1) <= 1.3: err(f"{i}.{k}: changed too much (similarity {r:.2f}, len {len(a)}->{len(b)})")
blob = " ".join(str(x.get(k, "")) for x in new.values() for k in ZH)
for name, pat in {"演演": r"演演", "代碼": r"(?<!程式)代碼", "SLA 協定": r"服務(水準|水平|等級)協定", "訪問": r"訪問", "用戶": r"用戶(?!端)",
                  "網絡": r"網絡", "軟件": r"軟件", "默認": r"默認", "(?<!演)算法": r"(?<!演)算法"}.items():
    n = len(re.findall(pat, blob))
    if n: err(f"'{name}' still appears {n} times")
if len(re.findall(r"數據", blob)) > 1: err("'數據' should be localized (allow at most 1 statistical use)")
e1108 = str(new.get(1108, {}).get("exp", ""))
if not re.search(r"[一-鿿]", e1108) or len(re.findall(r"[A-Za-z]{4,}", e1108)) > 8: err("1108.exp must be translated to Chinese")
print("changed fields:", changed)
if errors:
    print(f"{len(errors)} problem(s):"); [print(" -", e) for e in errors[:60]]; sys.exit(1)
print("ALL CHECKS PASSED")
