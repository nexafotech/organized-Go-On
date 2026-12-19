with open('app/services/principal_export_service.py', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('class NumberedCanvas')
if idx != -1:
    print(text[idx:idx+900].encode('ascii', errors='replace').decode('ascii'))
