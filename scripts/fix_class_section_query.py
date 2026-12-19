# Update app/services/principal_export_service.py
with open("app/services/principal_export_service.py", "r", encoding="utf-8") as f:
    text = f.read()

old_query = "class_count = db.query(ClassSection).filter(ClassSection.department == dept).count()"
new_query = "class_count = db.query(ClassSection.id).join(Student, Student.class_id == ClassSection.id).filter(Student.department == dept).distinct().count()"

text = text.replace(old_query, new_query)

with open("app/services/principal_export_service.py", "w", encoding="utf-8") as f:
    f.write(text)
print("Updated principal_export_service.py")

# Update app/api/principal.py
with open("app/api/principal.py", "r", encoding="utf-8") as f:
    text = f.read()

old_c_count = "c_count = db.query(ClassSection).filter(ClassSection.department == dept).count()"
new_c_count = "c_count = db.query(ClassSection.id).join(Student, Student.class_id == ClassSection.id).filter(Student.department == dept).distinct().count()"
text = text.replace(old_c_count, new_c_count)

# In get_department_detail: classes = db.query(ClassSection)...
old_classes_query = "classes = db.query(ClassSection).filter(ClassSection.department == dept_name).all()"
new_classes_query = "classes = db.query(ClassSection).join(Student, Student.class_id == ClassSection.id).filter(Student.department == dept_name).distinct().all()"
text = text.replace(old_classes_query, new_classes_query)

with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.write(text)
print("Updated app/api/principal.py")
