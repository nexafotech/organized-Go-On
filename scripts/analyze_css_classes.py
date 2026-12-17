with open('app/static/css/admin_style.css', 'r', encoding='utf-8') as f:
    text = f.read()

import re
rules = re.findall(r'(\.[a-zA-Z0-9_\-]+)\s*\{', text)
unique_classes = sorted(list(set(rules)))
print(f"Total unique classes in admin_style.css: {len(unique_classes)}")
print("Sample classes:", unique_classes[:40])
