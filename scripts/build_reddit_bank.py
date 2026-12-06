"""Build original exercises inspired by public study discussions, not copied questions."""
import argparse
from collections import Counter
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts import build_original_bank as original

SOURCE = ROOT / "content" / "reddit_2026"
BANK_ID = "reddit-2026"
ALLOCATION = {"1": 24, "2": 15, "3": 20, "4": 20, "5": 19, "6": 18, "7": 19, "8": 15}
NOTICE = "Reddit 公開學習討論啟發的原創題，非貼文題目轉載、非官方或考試回憶題。討論只提供教學方向，答案依據另列正式來源。AI 編輯複審不等於人工專家驗證或獨立正確率測量。"
OPTIONS = {"bank_id": BANK_ID, "allocation": ALLOCATION, "first_id": 2026101, "notice": NOTICE}


def build(source_dir=SOURCE):
    original.require("discussions" in original.load(source_dir / "sources.json"), "Missing discussion registry")
    result = original.build(source_dir, **OPTIONS)
    additions = [q for q in result[0] if q["id"] >= 2026121]
    types = Counter(q.get("item_type") for q in additions)
    original.require(None not in types and len(types) >= 10, "Insufficient new-question reasoning diversity")
    original.require(max(types.values()) <= len(additions) * 0.2, "One reasoning type exceeds 20 percent of additions")
    original.require(len({q["topic"] for q in additions}) == len(additions), "Repeated new-question topic")
    return result


def write_outputs(check=False, root=ROOT, source_dir=SOURCE):
    build(source_dir)
    return original.write_outputs(check=check, root=root, source_dir=source_dir, **OPTIONS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    write_outputs(check=parser.parse_args().check)
