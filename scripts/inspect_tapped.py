import re

with open('tapped_ui_dump.xml', 'r', encoding='utf-8', errors='ignore') as f:
    c = f.read()

texts = [t for t in re.findall(r'text="([^"]*)"', c) if t]
desc = [d for d in re.findall(r'content-desc="([^"]*)"', c) if d]

print("=== TEXTS ON SCREEN AFTER TAP ===")
for t in texts:
    print(" -", t)

print("=== CONTENT DESCRIPTIONS AFTER TAP ===")
for d in desc:
    print(" -", d)
