with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'Colors\.white', text))
print(f"Total Colors.white: {len(matches)}")
for i, m in enumerate(matches):
    start = max(0, m.start() - 80)
    end = min(len(text), m.end() + 80)
    print(f"\n--- Occurrence {i+1} ---")
    print(text[start:end].replace('\n', ' '))
