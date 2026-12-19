with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if l.startswith('@router.post("/faculty"') or l.startswith('@router.post("/students"'):
        print(f"Line {i+1}: {l.strip()}")
        for j in range(i, min(i + 45, len(lines))):
            print(f"  {lines[j].rstrip()}")
