with open('mobile/lib/services/hod_service.dart', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('downloadReportBytes')
if idx != -1:
    print(text[idx-50:idx+800].encode('ascii', errors='replace').decode('ascii'))
else:
    print('downloadReportBytes not found!')
