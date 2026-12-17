with open('app/schemas/user.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'FacultyCreate' in l:
        for j in range(max(0, i-5), min(len(lines), i+20)):
            print(f"{j+1}: {repr(lines[j])}")
        break
