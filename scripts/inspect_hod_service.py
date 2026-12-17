with open('mobile/lib/services/hod_service.dart', 'r', encoding='utf-8') as f:
    text = f.read()

import re
methods = re.findall(r'(Future<.*?>\s+\w+\(.*?\))', text)
print("HOD Service methods:")
for m in methods[:15]:
    print("-", m.replace('\n', ' '))
