"""驗收用：找出中文欄位中被錯誤插入空格的英文縮寫（例如 'O Auth'、'T ACACS+'）。
用法：python handoff/20261104-split-tokens-check.py  → 0 筆時結束碼 0。"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGIT = {"TCP 80", "SOC 3", "SP 800", "WPA2 PSK"}  # 原文本來就有空格的合法寫法

def check(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    qs = data if isinstance(data, list) else data["questions"]
    hits = []
    for q in qs:
        en = " ".join(str(q.get(k + "_en", "")) for k in ["q", "a", "b", "c", "d", "exp"])
        toks = {t for t in re.findall(r"[A-Za-z][A-Za-z0-9+]{2,}", en) if re.search(r"[A-Z].*[A-Z]", t)}
        for f in ["q", "a", "b", "c", "d", "exp", "detailed_exp"]:
            z = q.get(f) or ""
            for t in toks:
                for i in range(1, len(t)):
                    s = t[:i] + " " + t[i:]
                    if s in LEGIT:
                        continue
                    if re.search(r"(?<![A-Za-z])" + re.escape(s) + r"(?![A-Za-z])", z):
                        hits.append((q["id"], f, s))
    return hits

total = 0
for p in [ROOT / "questions.json", ROOT / "dist_static" / "questions.json"]:
    h = check(p)
    total += len(h)
    print(p.name, p.parent.name, len(h), h[:20])
sys.exit(1 if total else 0)
