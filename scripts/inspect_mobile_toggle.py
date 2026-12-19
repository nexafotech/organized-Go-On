with open('app/static/js/admin_app.js', 'r', encoding='utf-8', errors='replace') as f:
    text = f.read()

import re
m = re.search(r'function toggleMobileSidebar\(', text)
if m:
    start = m.start()
    print("toggleMobileSidebar found at", start)
    print(text[start:start+800])
