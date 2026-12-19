with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines: {len(lines)}")
for idx, line in enumerate(lines[-50:]):
    print(f"{len(lines)-50+idx+1}: {line.strip()[:100]}")
