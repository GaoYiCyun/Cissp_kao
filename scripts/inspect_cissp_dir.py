import sys, os
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
cissp_dir = Path(r"C:\CISSP")

print(f"Listing contents of {cissp_dir}:")
for root, dirs, files in os.walk(cissp_dir):
    print(f"\nDirectory: {root}")
    for d in dirs:
        print(f"  [DIR]  {d}")
    for f in files:
        fpath = Path(root) / f
        size_kb = fpath.stat().st_size / 1024
        print(f"  [FILE] {f} ({size_kb:.1f} KB)")
