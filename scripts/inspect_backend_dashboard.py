with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('dashboard-stats')
if idx != -1:
    print("dashboard-stats route snippet:")
    print(text[idx-50:idx+1500])
