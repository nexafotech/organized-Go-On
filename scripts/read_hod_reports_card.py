with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('Department Reports & Exports')
sub = text[idx-100:idx+2500]
print(sub.encode('ascii', errors='replace').decode('ascii'))
