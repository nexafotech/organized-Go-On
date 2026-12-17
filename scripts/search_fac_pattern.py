import os
import glob
import re

matches = []
for folder in ['app', 'tests', 'college_seed', 'jeson demo', 'scripts']:
    for root, dirs, files in os.walk(folder):
        for f in files:
            if f.endswith(('.py', '.json', '.html', '.js')):
                p = os.path.join(root, f)
                try:
                    with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                        content = fp.read()
                        found = re.findall(r'FAC\d+', content)
                        if found:
                            matches.append((p, set(found)))
                except Exception:
                    pass

for p, found in matches[:30]:
    print(f"{p}: {found}")
