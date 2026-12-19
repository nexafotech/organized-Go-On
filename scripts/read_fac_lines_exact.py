with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

pos = 0
for i, l in enumerate(lines):
    if 'def generate_next_faculty_id' in l:
        pos = i
        break

for j in range(pos, pos+40):
    print(f"{j+1}: {repr(lines[j])}")
