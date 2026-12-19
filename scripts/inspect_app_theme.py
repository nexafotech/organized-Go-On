with open('mobile/lib/core/theme/app_theme.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
classes = re.findall(r'class\s+(\w+)', text)
print("Classes in app_theme.dart:", classes)
print("First 1500 chars:")
print(text[:1500].encode('ascii', errors='replace').decode('ascii'))
