with open('app/api/admin_app_updates.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if any(k in line for k in ['@router', 'def ', 'require_admin', 'Depends', 'current_user']):
        print(f"{i+1}: {line.strip()[:100]}")
