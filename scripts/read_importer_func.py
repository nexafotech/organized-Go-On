with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    text = f.read()

pos_fac = text.find('def import_faculty(')
print("=== import_faculty ===")
print(text[pos_fac:pos_fac+2500])

pos_stu = text.find('def import_students(')
print("=== import_students ===")
print(text[pos_stu:pos_stu+2500])
