import os
import re

patterns = [r'go-on', r'go-On', r'Go-on', r'GO-ON']
target_dirs = ['mobile/lib', 'mobile/web', 'app/templates', 'app/static', 'client']

# Exclude obvious technical files or minified builds
exclude_dirs = {'build', '.dart_tool', 'canvaskit', 'node_modules', '.git'}

findings = []

for tdir in target_dirs:
    for root, dirs, files in os.walk(tdir):
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        for f in files:
            if f.endswith(('.dart', '.html', '.js', '.json', '.css')):
                if f.endswith(('.min.js', 'flutter.js', 'flutter_bootstrap.js', 'main.dart.js')):
                    continue
                p = os.path.join(root, f)
                try:
                    with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                        lines = fp.readlines()
                    for line_num, line in enumerate(lines, 1):
                        sline = line.strip()
                        # Skip imports and filepaths/packages
                        if sline.startswith(('import ', 'export ', 'part ', '//', '/*', '*')):
                            continue
                        if 'package:' in sline or 'assets/' in sline:
                            continue
                        # Look for case-insensitive match
                        for pat in patterns:
                            matches = list(re.finditer(r'\b' + pat + r'\b', sline, re.IGNORECASE))
                            if not matches:
                                continue
                            # Filter out URLs, technical domains, package ids
                            if any(dom in sline for dom in ['nexafotech.com', 'catalystappsail', 'trycloudflare', 'com.aifaceattendance', 'go-on-web', 'go-on-backend']):
                                continue
                            if any(code_k in sline for code_k in ['name="go-on', 'id="go-on', 'class="go-on', 'name: "go-on']):
                                continue
                            for m in matches:
                                word = m.group(0)
                                if word != 'Go-On':
                                    findings.append((p, line_num, word, sline))
                                    break
                except Exception as e:
                    pass

print(f"Total inconsistent brand instances found: {len(findings)}")
for p, lnum, word, line in findings:
    print(f"{p}:{lnum} [{word}] -> {line[:120]}")
