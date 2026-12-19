with open('app/static/js/admin_app.js', 'r', encoding='utf-8', errors='replace') as f:
    text = f.read()

import re
m = re.search(r'function switchTab\(', text)
if m:
    start = m.start()
    print(text[start+1200:start+2200])
