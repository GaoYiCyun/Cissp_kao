"""產生 19 雙模型逐題審核的批次檔（以目前 questions.json 為準）。
用法：python -I -X utf8 handoff/prepare_19_batches.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "handoff" / "19-review" / "batches"
SIZE = 25
qs = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
OUT.mkdir(parents=True, exist_ok=True)
for n in range(0, len(qs), SIZE):
    items = []
    for q in qs[n:n + SIZE]:
        fields = {"q": {"en": q.get("q_en", ""), "zh": q.get("q", "")}}
        for k in "abcd":
            fields[k] = {"en": q.get(f"{k}_en", ""), "zh": q.get(k, "")}
        fields["exp"] = {"en": q.get("exp_en", ""), "zh": q.get("exp", "")}
        for k in "abcd":
            if (q.get(f"opt_{k}_exp") or "").strip():
                fields[f"opt_{k}_exp"] = {"en": None, "zh": q[f"opt_{k}_exp"]}
        it = {"id": q["id"], "ans": q["ans"], "source_bank": q.get("source_bank"), "fields": fields}
        if q.get("image"):
            it["image"] = q["image"]
        items.append(it)
    nnn = f"{n // SIZE + 1:03d}"
    (OUT / f"batch-{nnn}.json").write_text(json.dumps({"batch": int(nnn), "items": items}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{(len(qs) + SIZE - 1) // SIZE} batches")
