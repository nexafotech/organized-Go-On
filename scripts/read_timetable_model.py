with open('app/models/academic.py', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('class TimetableEntry')
print(text[idx:idx+800].encode('ascii', errors='replace').decode('ascii'))
