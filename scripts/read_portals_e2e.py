with open('scripts/verify_portals_e2e.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'password[\'"]?\s*[:=]\s*[\'"]([^\'"]+)[\'"]', text)
print("Passwords in verify_portals_e2e.py:", matches)
print(text[:1500])
