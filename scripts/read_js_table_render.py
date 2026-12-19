with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for j in range(6880, min(6960, len(lines))):
    print(f"{j+1}: {lines[j].rstrip()}")
