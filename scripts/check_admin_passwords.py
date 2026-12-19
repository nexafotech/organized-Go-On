with open('tests/test_super_admin_account_management.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.findall(r'password[\'"]?\s*[:=]\s*[\'"]([^\'"]+)[\'"]', text)
print("Passwords in test_super_admin_account_management.py:", set(matches))
