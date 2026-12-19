text = open('app/templates/admin_panel.html', encoding='utf-8').read()
for line in text.splitlines():
    if 'data-tab=' in line and any(w in line for w in ['notifications', 'academic', 'principal']):
        print(line.strip())
