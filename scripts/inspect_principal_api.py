with open('app/api/deps.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'def get_current_principal_institution', text)
if m:
    print(text[m.start():m.start()+1000])
