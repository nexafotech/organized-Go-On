with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('Widget _buildExportCard')
sub = text[idx:idx+2500]
print(sub.encode('ascii', errors='replace').decode('ascii'))
