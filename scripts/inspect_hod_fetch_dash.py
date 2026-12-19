with open('mobile/lib/services/hod_service.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'Future<HodDashboardData\?>\s+fetchDashboard', text)
if m:
    print(text[m.start():m.start()+1500])
