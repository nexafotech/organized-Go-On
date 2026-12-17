with open('mobile/lib/core/theme/app_tokens.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
classes = re.findall(r'class\s+(\w+)', text)
print("Classes in app_tokens.dart:", classes)
print("First 2000 chars:")
print(text[:2000].encode('ascii', errors='replace').decode('ascii'))
