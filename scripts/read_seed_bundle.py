with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find('def import_college_seed_bundle(')
print("=== import_college_seed_bundle ===")
print(text[pos:pos+2500])
