with open('scripts/verify_principal_dashboard_visual.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
for i in range(25, min(70, len(lines))):
    safe_line = lines[i].rstrip().encode('ascii', 'replace').decode('ascii')
    print(f'{i+1}: {safe_line}')
