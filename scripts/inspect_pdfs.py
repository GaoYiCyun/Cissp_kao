import pypdf, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

pdf_dir = Path(r"C:\CISSP")

for fname in ["鸿鹄论坛_Revise_CISSP.pdf", "鸿鹄论坛_CISSP_Study_Guide_oReilly.pdf"]:
    fpath = pdf_dir / fname
    if fpath.exists():
        reader = pypdf.PdfReader(str(fpath))
        print(f"\n==================================================")
        print(f"{fname}")
        print(f"Total pages: {len(reader.pages)}")
        
        # Sample text from first 3 pages and mid pages
        print("\n--- Page 1 text snippet ---")
        print(reader.pages[0].extract_text()[:400])
        
        if len(reader.pages) > 10:
            print("\n--- Page 10 text snippet ---")
            print(reader.pages[9].extract_text()[:400])
