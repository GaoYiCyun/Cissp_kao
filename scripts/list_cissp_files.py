import os, sys
sys.stdout.reconfigure(encoding='utf-8')

for root, dirs, files in os.walk(r'C:\CISSP'):
    for f in files:
        p = os.path.join(root, f)
        print(f"{p} ({os.path.getsize(p)} bytes)")
