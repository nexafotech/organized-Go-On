with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
patterns = [r'0xFF2B1A13', r'0xFFFFF8F0', r'0xFFF1EAE1', r'0xFFDCCFBF']
for pat in patterns:
    matches = list(re.finditer(pat, text))
    print(f"Pattern {pat}: {len(matches)} occurrences")
    for m in matches[:5]:
        start = max(0, m.start() - 80)
        end = min(len(text), m.end() + 100)
        print("  ...", text[start:end].replace('\n', ' '), "...")
