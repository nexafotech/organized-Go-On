with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('def import_timetable(')
print(text[pos+3500:pos+7000])
