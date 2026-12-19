path = 'mobile/lib/faculty/screens/faculty_notification_history_screen.dart'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

text = text.replace("import '../../student/screens/student_attendance_report_screen.dart';\n", "")
text = text.replace("import '../../student/screens/student_attendance_report_screen.dart';\r\n", "")

# Also improve the destination label
old_lbl = "'Linked destination: ${item.targetRoute ?? ''}'"
new_lbl = "item.targetRoute == 'student_attendance' ? 'View My Attendance Details' : 'Linked destination: ${item.targetRoute ?? ''}'"
if old_lbl in text:
    text = text.replace(old_lbl, new_lbl)

with open(path, 'w', encoding='utf-8') as f:
    f.write(text)
print('Done')
