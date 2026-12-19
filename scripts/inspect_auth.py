with open('app/api/auth.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(218, 275):
    if i < len(lines):
        safe_line = lines[i].encode('ascii', errors='replace').decode('ascii')
        print(f"{i+1}: {safe_line}", end='')
