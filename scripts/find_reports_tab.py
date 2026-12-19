with open('mobile/lib/hod/screens/hod_dashboard_screen.dart', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'Department Reports & Exports' in l:
        print(f"Line {i+1}: {l.strip()}")
        # print previous 25 lines to see the enclosing widget/method
        for j in range(max(0, i-25), i+5):
            print(f"  {j+1}: {lines[j]}", end='')
