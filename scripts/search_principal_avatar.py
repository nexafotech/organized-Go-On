with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
matches = re.finditer(r'(UserAvatarWidget|CircleAvatar|avatar)', text, re.IGNORECASE)
for m in matches:
    start = max(0, m.start() - 60)
    end = min(len(text), m.end() + 100)
    print("Match at", m.start(), ":", text[start:end].replace('\n', ' '))
