with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('dashboard-stats')
if idx != -1:
    print(text[idx+1200:idx+2500])
