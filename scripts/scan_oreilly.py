import pypdf, sys, re
sys.stdout.reconfigure(encoding='utf-8')

pdf_path = r"C:\CISSP\鸿鹄论坛_CISSP_Study_Guide_oReilly.pdf"
reader = pypdf.PdfReader(pdf_path)

print(f"Total pages in Study Guide: {len(reader.pages)}")

# Search for question patterns: "1. ", "Question", "A.", "B.", "C.", "D."
q_pages = []
for idx, page in enumerate(reader.pages):
    text = page.extract_text()
    if re.search(r'\b[1-9][0-9]?\.\s+[A-Z]', text) or 'Review Questions' in text or 'Quick Check' in text or 'Self-Assessment' in text:
        q_pages.append((idx + 1, text[:300]))

print(f"Pages with possible questions/checks: {len(q_pages)}")
for pnum, snippet in q_pages[:10]:
    print(f"\n[Page {pnum}]")
    print(snippet.replace('\n', ' '))
