with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'sub_dry_run' in l:
        print(f"Line {i+1}: {l.strip()}")
