with open('app/templates/admin_panel.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

import re
for idx, line in enumerate(lines):
    m = re.search(r'id=["\']tab-([a-zA-Z0-9_\-]+)["\']', line)
    if m:
        print(f"Line {idx+1:4d}: tab-{m.group(1)}")
