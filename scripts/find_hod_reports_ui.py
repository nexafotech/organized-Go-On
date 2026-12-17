with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    text = f.read()

keywords = ['Department Reports', 'Department Attendance Log', 'Faculty Substitution History', 'export_hod', '/reports/']
for kw in keywords:
    idx = 0
    while True:
        idx = text.find(kw, idx)
        if idx == -1:
            break
        print(f"Keyword '{kw}' found at {idx}:")
        print(text[max(0, idx-100):min(len(text), idx+300)].encode('ascii', errors='replace').decode('ascii'))
        print('='*50)
        idx += len(kw)
