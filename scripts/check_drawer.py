import re

with open('drawer_ui_dump.xml', 'r', encoding='utf-8', errors='ignore') as f:
    c = f.read()

texts = [t for t in re.findall(r'text="([^"]*)"', c) if t]
desc = [d for d in re.findall(r'content-desc="([^"]*)"', c) if d]

print("=== DRAWER MATCHES ===")
for t in texts:
    if any(k in t.lower() for k in ['go-on', 'attendance', 'present', 'showmiya', 'class']):
        print("Text:", t)

for d in desc:
    if any(k in d.lower() for k in ['go-on', 'attendance', 'present', 'showmiya', 'class']):
        print("Desc:", d)
