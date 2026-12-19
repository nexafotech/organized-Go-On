with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'can_import' in l:
        print(f"Line {i+1}: {l.strip()}")
