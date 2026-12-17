with open('app/main.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
m = re.search(r'flutter_web_dir', text)
if m:
    start = m.start()
    print(text[start-100:start+600])
