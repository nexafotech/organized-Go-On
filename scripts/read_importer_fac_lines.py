with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'def import_faculty(' in l:
        for j in range(i, i+90):
            print(f"{j+1}: {lines[j].rstrip()}")
        break
