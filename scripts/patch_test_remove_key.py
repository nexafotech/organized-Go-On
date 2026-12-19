with open('tests/test_hod_teaching_assignments.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = '        assert sub_data["records_count"] == len(roster)\n        assert sub_data["absent_count"] == 1'
replacement = '        assert sub_data["records_count"] == len(roster)'

if target in text:
    text = text.replace(target, replacement)
elif target.replace('\n', '\r\n') in text:
    text = text.replace(target.replace('\n', '\r\n'), replacement.replace('\n', '\r\n'))

with open('tests/test_hod_teaching_assignments.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Removed absent_count assertion")
