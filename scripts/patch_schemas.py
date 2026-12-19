with open('app/schemas/student_auth.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = """    half_day_present: int = 0
    half_day_absent: int = 0"""

replacement = """    full_day_present: int = 0
    full_day_absent: int = 0
    half_day_present: int = 0
    half_day_absent: int = 0"""

if target in text:
    text = text.replace(target, replacement, 1)
    with open('app/schemas/student_auth.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print('Updated student_auth.py')
else:
    print('Target not found in student_auth.py')

# Update app/api/student.py
with open('app/api/student.py', 'r', encoding='utf-8') as f:
    text = f.read()

target2 = """        half_day_present=overall.get("half_day_present", 0),
        half_day_absent=overall.get("half_day_absent", 0),"""

replacement2 = """        full_day_present=overall.get("full_day_present", 0),
        full_day_absent=overall.get("full_day_absent", 0),
        half_day_present=overall.get("half_day_present", 0),
        half_day_absent=overall.get("half_day_absent", 0),"""

if target2 in text:
    text = text.replace(target2, replacement2, 1)
    with open('app/api/student.py', 'w', encoding='utf-8') as f:
        f.write(text)
    print('Updated student.py')
else:
    print('Target2 not found in student.py')
