with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('void _showExportSheet')
if idx != -1:
    print(text[idx:idx+1500].encode('ascii', errors='replace').decode('ascii'))
else:
    print('_showExportSheet not found!')
