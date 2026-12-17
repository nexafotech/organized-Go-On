with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = list(re.finditer(r'0xFFFFF8F0', text))
print(f"Total 0xFFFFF8F0: {len(matches)}")
for i, m in enumerate(matches):
    start = max(0, m.start() - 100)
    end = min(len(text), m.end() + 100)
    print(f"\n--- Occurrence {i+1} ---")
    print(text[start:end].replace('\n', ' '))
