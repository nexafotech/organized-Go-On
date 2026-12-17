import os
import re

dart_files = []
for root, dirs, files in os.walk('mobile/lib'):
    for f in files:
        if f.endswith('.dart'):
            dart_files.append(os.path.join(root, f))

print(f"Total Dart files: {len(dart_files)}")

# Search for any occurrence of 'go-on' or 'go-On' or 'Go-on' (case insensitive)
pat = re.compile(r'go-on', re.IGNORECASE)

findings = []
for p in sorted(dart_files):
    with open(p, 'r', encoding='utf-8', errors='ignore') as f:
        for idx, line in enumerate(f, 1):
            s = line.strip()
            if s.startswith(('//', '/*', '*')):
                continue
            matches = pat.findall(line)
            if matches:
                # check if there's any match that isn't 'Go-On'
                # or even if it is 'Go-On', let's see what it is
                for m in re.finditer(pat, line):
                    word = m.group(0)
                    findings.append((p, idx, word, s))

print(f"Total occurrences in Dart files: {len(findings)}")
for p, idx, word, s in findings:
    # Filter out API URLs or paths if obvious
    print(f"{p}:{idx} [{word}] -> {s[:110]}")
