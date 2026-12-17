with open('app/schemas/academic.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
for model in ['FacultyCreate', 'StudentCreate', 'FacultyOut', 'StudentOut']:
    m = re.search(rf'class {model}\b.*?:', text)
    if m:
        pos = m.start()
        print(f"=== {model} in academic.py ===")
        print(text[pos:pos+800])
