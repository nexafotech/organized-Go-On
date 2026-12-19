with open('app/api/notifications.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if any(k in line for k in ['admin_router', 'def ', 'require_admin', 'get_current_user']):
        print(f"{i+1}: {line.strip()[:100]}")
