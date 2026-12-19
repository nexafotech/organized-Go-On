with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('def generate_next_faculty_id')
print(text[pos:pos+700])
