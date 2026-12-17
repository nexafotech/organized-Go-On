with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'triggerSeedImport' in l:
        print(f"Line {i+1}: {l.strip()}")
        for j in range(i, i+15):
            print(f"  {lines[j].rstrip()}")
        break
