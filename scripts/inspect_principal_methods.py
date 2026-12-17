with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
methods = re.findall(r'Widget\s+(_build\w+)\s*\(', text)
print("Principal methods:")
for m in methods:
    print("-", m)
