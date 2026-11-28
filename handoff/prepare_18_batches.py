"""把官方題庫切成審核批次，給 agy（Gemini）逐批審翻譯。

用法：python -I -X utf8 handoff/prepare_18_batches.py [--size 25]
輸出：handoff/18-review/batches/batch-NNN.json
已存在的批次檔不會覆寫（避免審到一半的批次內容改變）。
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "handoff" / "18-review" / "batches"
PAIRED = ("q", "a", "b", "c", "d", "exp")
ZH_ONLY = ("opt_a_exp", "opt_b_exp", "opt_c_exp", "opt_d_exp")


def item(q):
    fields = {}
    for f in PAIRED:
        zh, en = (q.get(f) or "").strip(), (q.get(f + "_en") or "").strip()
        if zh or en:
            fields[f] = {"en": en, "zh": zh}
    for f in ZH_ONLY:
        zh = (q.get(f) or "").strip()
        if zh:
            fields[f] = {"zh": zh}
    return {
        "id": q["id"],
        "content_hash": q["content_hash"],
        "ans": q["ans"],
        "source_bank": q.get("source_bank"),
        "scenario_group": q.get("scenario_group"),
        "fields": fields,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=25)
    args = ap.parse_args()
    qs = json.loads((ROOT / "questions.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    made = 0
    for n, start in enumerate(range(0, len(qs), args.size), 1):
        path = OUT / f"batch-{n:03d}.json"
        if path.exists():
            continue
        chunk = [item(q) for q in qs[start:start + args.size]]
        path.write_text(json.dumps({"batch": n, "items": chunk}, ensure_ascii=False, indent=1), encoding="utf-8")
        made += 1
    print(f"{len(qs)} 題，新建 {made} 個批次檔於 {OUT}")


if __name__ == "__main__":
    main()
