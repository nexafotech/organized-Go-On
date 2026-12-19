with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

pos = 0
for i, l in enumerate(lines):
    if 'function displayImportResults(' in l:
        pos = i
        break

for j in range(pos, min(pos+120, len(lines))):
    print(f"{j+1}: {lines[j].rstrip()}")
