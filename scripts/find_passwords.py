import os
import glob
import re

for folder in ['scripts', 'tests']:
    for fpath in glob.glob(f'{folder}/**/*.py', recursive=True):
        try:
            with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
                if 'principal' in content and 'password' in content.lower():
                    m = re.findall(r'[\'"]password[\'"]\s*:\s*[\'"]([^\'"]+)[\'"]', content)
                    if m:
                        print(fpath, m[:3])
        except Exception:
            pass
