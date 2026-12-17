import re

with open('app/static/css/admin_style.css', 'r', encoding='utf-8') as f:
    text = f.read()

headers = re.findall(r'/\*+([^*]+)\*+/', text)
print(f"Total CSS comment headers: {len(headers)}")
for h in headers[:40]:
    s = h.strip()
    if len(s) > 3 and not s.startswith('!'):
        print("-", s[:80])
