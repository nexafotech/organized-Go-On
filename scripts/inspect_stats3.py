with open('app/api/admin.py', 'r', encoding='utf-8', errors='ignore') as f:
    text = f.read()

import re
match = re.search(r'dashboard-stats', text)
if match:
    start = match.start()
    print(text[start+2800:start+4000])
