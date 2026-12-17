with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    content = f.read()

import re
pattern = r'function prefillAdminCreds\(\)\s*\{[\s\S]*?\}'
if re.search(pattern, content):
    content = re.sub(pattern, '// Pre-fill credentials removed for production security hardening', content)
    with open('app/static/js/admin_app.js', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully removed prefillAdminCreds from admin_app.js")
else:
    print("Pattern not found!")
