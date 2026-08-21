import urllib.request, json, re, sys
sys.stdout.reconfigure(encoding='utf-8')

def test_url(url):
    print(f"Testing {url} ...")
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            content = resp.read().decode('utf-8')
            return content
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None

# Check index.html
html = test_url('https://cissp.chapmankao.com/')
if html:
    print("Fetched index.html successfully!")
    # Check title / brand-sub
    for line in html.splitlines():
        if 'brand-sub' in line or 'statTodayAccuracy' in line or 'tabTodayMistakes' in line:
            print(f"  HTML line: {line.strip()}")

# Check questions.json
q_json = test_url('https://cissp.chapmankao.com/questions.json')
if q_json:
    data = json.loads(q_json)
    print(f"questions.json on cissp.chapmankao.com has {len(data)} questions!")
    print(f"First ID: {data[0].get('id')}, Last ID: {data[-1].get('id')}")
