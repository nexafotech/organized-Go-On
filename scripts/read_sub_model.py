with open('app/models/hod.py', 'r', encoding='utf-8') as f:
    text = f.read()

idx = text.find('class FacultySubstitution')
print(text[idx:idx+1500].encode('ascii', errors='replace').decode('ascii'))
