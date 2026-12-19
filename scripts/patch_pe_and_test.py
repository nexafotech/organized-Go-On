# Fix policy_engine.py
with open("app/engines/policy_engine.py", "r", encoding="utf-8") as f:
    pe_code = f.read()

old_pe_block = """        classes = (
            self.db.query(ClassSection)
            .filter(ClassSection.department == department)
            .order_by(ClassSection.year.asc(), ClassSection.section.asc())
            .all()
        )

        class_summaries = []
        dept_total_present = 0
        dept_total_eligible = 0
        dept_student_count = 0
        dept_shortage_count = 0

        for cs in classes:
            c_sum = self.calculate_class_attendance_summary(cs.id, date_from, date_to)
            class_summaries.append({
                "class_id": cs.id,
                "class_name": f"{cs.year} Year {cs.department} - Section {cs.section}",
                "year": cs.year,
                "section": cs.section,
                "student_count": c_sum["student_count"],
                "overall_percentage": c_sum["overall_percentage"],
                "shortage_count": c_sum["shortage_count"],
            })"""

new_pe_block = """        classes = (
            self.db.query(ClassSection)
            .order_by(ClassSection.name.asc())
            .all()
        )

        class_summaries = []
        dept_total_present = 0
        dept_total_eligible = 0
        dept_student_count = 0
        dept_shortage_count = 0

        for cs in classes:
            c_sum = self.calculate_class_attendance_summary(cs.id, date_from, date_to)
            class_summaries.append({
                "class_id": cs.id,
                "class_name": cs.name,
                "student_count": c_sum["student_count"],
                "overall_percentage": c_sum["overall_percentage"],
                "shortage_count": c_sum["shortage_count"],
            })"""

old_shortage_block = """                cs = st.class_section
                shortage_items.append({
                    "student_id": st.id,
                    "student_name": st.full_name,
                    "register_number": st.roll_number,
                    "class_id": st.class_id,
                    "department": st.department,
                    "year": cs.year if cs else None,
                    "section": cs.section if cs else None,
                    "present_periods": st_att["present"],
                    "total_periods": st_att["total"],
                    "percentage": st_att["percentage"],
                    "status": st_att["status"],
                    "shortage_margin": round(thresh - st_att["percentage"], 1),
                    "required_future_classes": st_att.get("required_future_classes", 0),
                    "estimated_working_days": st_att.get("estimated_working_days", 0),
                })"""

new_shortage_block = """                cs = st.class_section
                shortage_items.append({
                    "student_id": st.id,
                    "student_name": st.full_name,
                    "register_number": st.roll_number,
                    "class_id": st.class_id,
                    "class_name": cs.name if cs else "—",
                    "department": st.department,
                    "present_periods": st_att["present"],
                    "total_periods": st_att["total"],
                    "percentage": st_att["percentage"],
                    "status": st_att["status"],
                    "shortage_margin": round(thresh - st_att["percentage"], 1),
                    "required_future_classes": st_att.get("required_future_classes", 0),
                    "estimated_working_days": st_att.get("estimated_working_days", 0),
                })"""

pe_code = pe_code.replace(old_pe_block, new_pe_block)
pe_code = pe_code.replace(old_shortage_block, new_shortage_block)

with open("app/engines/policy_engine.py", "w", encoding="utf-8") as f:
    f.write(pe_code)
print("SUCCESS: policy_engine.py fixed")

# Fix tests/test_attendance_policy_redesign.py
with open("tests/test_attendance_policy_redesign.py", "r", encoding="utf-8") as f:
    test_code = f.read()

test_code = test_code.replace(
    'token = create_access_token(data={"sub": admin.username, "role": "ADMIN", "id": admin.id})',
    'token = create_access_token(subject=admin.username, role="ADMIN")'
)

with open("tests/test_attendance_policy_redesign.py", "w", encoding="utf-8") as f:
    f.write(test_code)
print("SUCCESS: test_attendance_policy_redesign.py fixed")
