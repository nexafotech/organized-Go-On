with open('mobile/lib/principal/screens/principal_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'Widget _buildMetricCard\b', text)
if m:
    print(text[m.start()+800:m.start()+2000])
