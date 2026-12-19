with open('mobile/lib/hod/screens/hod_messages_sheet.dart', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(708, 720):
    print(f'{i+1}: {repr(lines[i])}')
for i in range(910, 922):
    print(f'{i+1}: {repr(lines[i])}')
