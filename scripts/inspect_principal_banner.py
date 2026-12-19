with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'College Today\'s Attendance', text)
if m:
    start = max(0, m.start() - 100)
    end = min(len(text), m.end() + 600)
    print("Match at", m.start(), ":\n", text[start:end])
else:
    print("Not found directly")
