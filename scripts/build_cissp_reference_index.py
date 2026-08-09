from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.reference_materials import build_reference_index

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a page-addressable CISSP reference index.")
    parser.add_argument("--materials-root", default=r"C:\CISSP")
    parser.add_argument("--output", default=str(ROOT / "data" / "cissp_reference_index.json"))
    args = parser.parse_args()

    output_path = Path(args.output).resolve()
    index = build_reference_index(Path(args.materials_root).resolve())
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary_path.write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    temporary_path.replace(output_path)

    repair_chunks = sum(bool(item["supports_repairs"]) for item in index["chunks"])
    print(f"output={output_path}")
    print(f"materials={len(index['materials'])}")
    print(f"chunks={len(index['chunks'])}")
    print(f"repair_evidence_chunks={repair_chunks}")


if __name__ == "__main__":
    main()
