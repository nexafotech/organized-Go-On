with open('app/services/admin_export_service.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
print("Pages supported in admin_export_service:")
for m in re.finditer(r'def generate_\w+_export', text):
    print(" ", m.group(0))

for m in re.finditer(r'bulk[-_]import', text, re.IGNORECASE):
    print("Found bulk-import reference at character", m.start())
