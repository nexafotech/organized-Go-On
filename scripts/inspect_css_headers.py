with open('app/static/css/admin_style.css', 'r', encoding='utf-8') as f:
    text = f.read()

import re
comments = re.findall(r'/\*.*?\*/', text, re.DOTALL)
print(f"Found {len(comments)} comment headers in admin_style.css:")
for c in comments[:30]:
    c_clean = ' '.join(c.split())
    if len(c_clean) < 80:
        print("  -", c_clean)
