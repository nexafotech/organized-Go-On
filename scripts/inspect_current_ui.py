import re

with open('current_ui_dump.xml', 'r', encoding='utf-8', errors='ignore') as f:
    c = f.read()

texts = [t for t in re.findall(r'text="([^"]*)"', c) if t]
desc = [d for d in re.findall(r'content-desc="([^"]*)"', c) if d]

print("=== TEXTS ON SCREEN ===")
for t in texts:
    print(" -", t)

print("=== CONTENT DESCRIPTIONS ON SCREEN ===")
for d in desc:
    print(" -", d)
