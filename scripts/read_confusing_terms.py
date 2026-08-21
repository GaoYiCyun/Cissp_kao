import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
txt_path = Path(r"C:\CISSP\IVAN給的資料\考試中常混淆名詞.txt")
if txt_path.exists():
    try:
        content = txt_path.read_text(encoding='utf-8')
    except:
        content = txt_path.read_text(encoding='cp950')
    print("Content of 考試中常混淆名詞.txt:")
    print(content)
