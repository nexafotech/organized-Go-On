with open('app/models/attendance.py', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('class ClassSession')
print(text[idx:idx+1500].encode('ascii', errors='replace').decode('ascii'))
