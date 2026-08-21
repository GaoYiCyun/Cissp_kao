import socket, urllib.request, sys
sys.stdout.reconfigure(encoding='utf-8')

domain = "cissp.chapmankao.com"
print(f"Resolving DNS for {domain}:")
try:
    ip = socket.gethostbyname(domain)
    print(f"  IP: {ip}")
except Exception as e:
    print(f"  DNS error: {e}")

try:
    req = urllib.request.Request(f"https://{domain}/", headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as resp:
        print("\nResponse headers:")
        for k, v in resp.headers.items():
            print(f"  {k}: {v}")
except Exception as e:
    print(f"HTTP error: {e}")
