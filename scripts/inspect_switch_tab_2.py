with open('app/static/js/admin_app.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('function switchTab(')
if idx != -1:
    print(text[idx+1200:idx+2500])
