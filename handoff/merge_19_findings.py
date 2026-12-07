"""合併 19 雙模型審核結果，標記兩個模型是否都指出同一處。
用法：python -I -X utf8 handoff/merge_19_findings.py
輸出：handoff/19-review/merged.json
"""
import collections, json
from pathlib import Path

BASE = Path(__file__).resolve().parent / "19-review"
rows = []
by_loc = collections.defaultdict(list)
for rev in ("gpt", "gemini"):
    for f in sorted((BASE / "findings" / rev).glob("batch-*.findings.json")):
        nnn = f.stem.split("-")[1].split(".")[0]
        for it in json.loads(f.read_text(encoding="utf-8"))["items"]:
            for k, iss in enumerate(it["issues"]):
                r = {"key": f"{rev}|{nnn}|{it['id']}|{iss['field']}|{k}", "reviewer": rev, "batch": nnn,
                     "id": it["id"], **{x: iss.get(x, "") for x in ("field", "type", "severity", "current", "replacement", "reason")}}
                rows.append(r)
                by_loc[(it["id"], iss["field"])].append(r)

def overlap(a, b, zh):
    if not a["current"] or not b["current"]:
        return a["type"] == b["type"]
    i, j = zh.find(a["current"]), zh.find(b["current"])
    return i >= 0 and j >= 0 and i < j + len(b["current"]) and j < i + len(a["current"])

qs = {q["id"]: q for q in json.loads((BASE.parent.parent / "questions.json").read_text(encoding="utf-8"))}
for r in rows:
    zh = qs[r["id"]].get(r["field"]) or "" if r["field"] != "image" else ""
    r["agreed"] = any(o["reviewer"] != r["reviewer"] and overlap(r, o, zh) for o in by_loc[(r["id"], r["field"])])
(BASE / "merged.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
c = collections.Counter((r["reviewer"], r["severity"], r["agreed"]) for r in rows)
for k, v in sorted(c.items()):
    print(k, v)
print("types:", collections.Counter(r["type"] for r in rows).most_common())
