with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'Widget\s+_buildOverviewTab\s*\(', text)
if m:
    start = m.start()
    print("Found _buildOverviewTab at", start)
    print(text[start:start+3000])
