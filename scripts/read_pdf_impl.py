with open('app/services/principal_export_service.py', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('def export_custom_attendance_pdf')
print(text[idx:idx+2500].encode('ascii', errors='replace').decode('ascii'))
