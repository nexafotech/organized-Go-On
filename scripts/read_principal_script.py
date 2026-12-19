with open('scripts/verify_principal_dashboard_visual.py', 'r', encoding='utf-8') as f:
    text = f.read()
print(text[:2500].encode('ascii', errors='replace').decode('ascii'))
