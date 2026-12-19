with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for idx, line in enumerate(lines[:300]):
    if any(k in line.lower() for k in ['token', 'auth', 'login', 'storage']):
        print(f"{idx+1}: {line.strip()[:100]}")
