import os
import re

files_to_check = []
for root, dirs, files in os.walk('mobile/lib'):
    for f in files:
        if f.endswith('.dart'):
            files_to_check.append(os.path.join(root, f))

for root, dirs, files in os.walk('app'):
    for f in files:
        if f.endswith(('.html', '.js', '.py')):
            files_to_check.append(os.path.join(root, f))

for root, dirs, files in os.walk('client'):
    for f in files:
        if f.endswith(('.html', '.js', '.json')):
            if not f.endswith(('.min.js', 'flutter.js', 'flutter_bootstrap.js', 'main.dart.js')):
                files_to_check.append(os.path.join(root, f))

print(f"Total files to scan: {len(files_to_check)}")

# We want to identify any string literal or user-facing text with:
# go-on, go-On, Go-on, GO-ON, etc. where it's NOT already 'Go-On'
pattern = re.compile(r'(?i)\bgo-on\b')

results = []
for path in files_to_check:
    try:
        with open(path, 'r', encoding='utf-8', errors='ignore') as fp:
            for lnum, line in enumerate(fp, 1):
                # Search for matches
                matches = pattern.findall(line)
                if not matches:
                    continue
                # Skip comments
                sline = line.strip()
                if sline.startswith(('//', '/*', '*', '#')):
                    continue
                # Check each match
                for m in re.finditer(pattern, line):
                    val = m.group(0)
                    if val != 'Go-On':
                        results.append((path, lnum, val, sline))
                        break
    except Exception as e:
        pass

print(f"Total instances needing review: {len(results)}")
for path, lnum, val, sline in results:
    print(f"{path}:{lnum} [{val}] => {sline[:130]}")
