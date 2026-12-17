with open('app/api/deps.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if any(k in line for k in ['def get_current', 'class', 'UserRole', 'admin', 'role', 'session', 'token']):
        print(f"{i+1}: {line.strip()[:100]}")
