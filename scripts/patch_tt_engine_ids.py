with open('app/engines/timetable_engine.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = '"assignment_id": entry.assignment.id,'
replacement = '''"assignment_id": entry.assignment.id,
            "class_id": entry.assignment.class_id,
            "subject_id": entry.assignment.subject_id,'''

assert target in text
text = text.replace(target, replacement)
with open('app/engines/timetable_engine.py', 'w', encoding='utf-8') as f:
    f.write(text)
print('timetable_engine.py updated with class_id and subject_id')
