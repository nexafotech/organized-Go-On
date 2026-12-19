with open('app/services/hod_export_service.py', 'r', encoding='utf-8') as f:
    text = f.read()

print('hod_export_service.py lines count:', len(text.splitlines()))
print(text[:1200].encode('ascii', errors='replace').decode('ascii'))
