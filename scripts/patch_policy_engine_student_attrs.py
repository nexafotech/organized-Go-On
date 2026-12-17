with open("app/engines/policy_engine.py", "r", encoding="utf-8") as f:
    content = f.read()

# Fix 1 in calculate_class_attendance_summary
old_summary_block = """        students = (
            self.db.query(Student)
            .filter(Student.class_id == class_id, Student.is_deleted == False)
            .order_by(Student.register_number.asc())
            .all()
        )"""

new_summary_block = """        students = (
            self.db.query(Student)
            .filter(Student.class_id == class_id, Student.is_deleted == False)
            .order_by(Student.roll_number.asc())
            .all()
        )"""

old_dict_item = """            student_summaries.append({
                "student_id": st.id,
                "register_number": st.register_number,
                "name": st.name,
                "roll_number": st.roll_number,
                "total": tot,
                "present": pres,
                "absent": st_att["absent"],
                "od": st_att["od"],
                "percentage": pct,
                "status": st_att["status"],
                "is_shortage": is_shortage,
            })"""

new_dict_item = """            student_summaries.append({
                "student_id": st.id,
                "register_number": st.roll_number,
                "name": st.full_name,
                "roll_number": st.roll_number,
                "total": tot,
                "present": pres,
                "absent": st_att["absent"],
                "od": st_att["od"],
                "percentage": pct,
                "status": st_att["status"],
                "is_shortage": is_shortage,
            })"""

# Fix 2 in get_student_shortage_list
old_shortage_query = """        students = query.order_by(Student.register_number.asc()).all()"""
new_shortage_query = """        students = query.order_by(Student.roll_number.asc()).all()"""

old_shortage_item = """                shortage_items.append({
                    "student_id": st.id,
                    "student_name": st.name,
                    "register_number": st.register_number,
                    "class_id": st.class_id,
                    "department": st.department,
                    "year": st.year,
                    "section": st.section,
                    "present_periods": st_att["present"],
                    "total_periods": st_att["total"],
                    "percentage": st_att["percentage"],
                    "status": st_att["status"],
                    "shortage_margin": round(thresh - st_att["percentage"], 1),
                    "required_future_classes": st_att.get("required_future_classes", 0),
                    "estimated_working_days": st_att.get("estimated_working_days", 0),
                })"""

new_shortage_item = """                cs = st.class_section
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

content = content.replace(old_summary_block, new_summary_block)
content = content.replace(old_dict_item, new_dict_item)
content = content.replace(old_shortage_query, new_shortage_query)
content = content.replace(old_shortage_item, new_shortage_item)

with open("app/engines/policy_engine.py", "w", encoding="utf-8") as f:
    f.write(content)
print("SUCCESS: app/engines/policy_engine.py student attrs updated")
