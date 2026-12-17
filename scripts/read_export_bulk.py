with open('app/services/admin_export_service.py', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('bulk-import')
while pos != -1:
    print("=== Match ===")
    print(text[max(0, pos-50):pos+300])
    pos = text.find('bulk-import', pos+1)
