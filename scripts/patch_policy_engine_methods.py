import os

with open("app/engines/policy_engine.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update _status_counts and _safe_percentage
old_counts = """        if s == AttendanceStatus.NOT_ENTERED:
            ub = policy.unmarked_behavior
            if ub == "PRESENT":
                total += 1
                present += 1
            elif ub == "ABSENT":
                total += 1
                absent += 1
            elif ub == "EXCLUDED":
                excluded += 1
            else:  # NOT_ENTERED — keep separate
                not_entered += 1
                total += 1
            continue"""

new_counts = """        if s == AttendanceStatus.NOT_ENTERED:
            ub = policy.unmarked_behavior
            if ub == "PRESENT":
                total += 1
                present += 1
            elif ub == "ABSENT":
                total += 1
                absent += 1
            elif ub == "EXCLUDED":
                excluded += 1
            else:  # NOT_ENTERED — keep separate and exclude from denominator
                not_entered += 1
                excluded += 1
            continue"""

old_safe = """def _safe_percentage(present: int, total: int) -> float:
    \"\"\"Calculate percentage safely, returning 0.0 if total is 0.\"\"\"
    if total == 0:
        return 0.0
    return round((present / total) * 100, 2)"""

new_safe = """def _safe_percentage(present: float, total: float) -> float:
    \"\"\"Calculate percentage safely, returning 0.0 if total is 0, clamped between 0.0 and 100.0.\"\"\"
    if total <= 0:
        return 0.0
    pct = (present / total) * 100.0
    return round(min(100.0, max(0.0, pct)), 1)"""

# 2. Add class, department, and shortage list methods to AttendancePolicyEngine
new_methods = """
    def calculate_class_attendance_summary(
        self,
        class_id: int,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> Dict[str, Any]:
        \"\"\"
        Calculate authoritative class-level attendance summary across all enrolled students.
        \"\"\"
        students = (
            self.db.query(Student)
            .filter(Student.class_id == class_id, Student.is_deleted == False)
            .order_by(Student.register_number.asc())
            .all()
        )
        if not students:
            return {
                "class_id": class_id,
                "student_count": 0,
                "overall_percentage": 0.0,
                "shortage_count": 0,
                "warning_count": 0,
                "critical_count": 0,
                "students": []
            }

        student_summaries = []
        total_present = 0
        total_eligible = 0
        shortage_count = 0
        warning_count = 0
        critical_count = 0

        min_req = self.policy.minimum_percentage

        for st in students:
            st_att = self.calculate_student_attendance(st.id)
            pct = st_att["percentage"]
            tot = st_att["total"]
            pres = st_att["present"]

            total_present += pres
            total_eligible += tot

            is_shortage = pct < min_req if tot > 0 else False
            if is_shortage:
                shortage_count += 1
            if st_att["status"] == "CRITICAL":
                critical_count += 1
            elif st_att["status"] == "WARNING":
                warning_count += 1

            student_summaries.append({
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
            })

        overall_pct = _safe_percentage(total_present, total_eligible)

        return {
            "class_id": class_id,
            "student_count": len(students),
            "total_eligible_units": total_eligible,
            "total_credited_units": total_present,
            "overall_percentage": overall_pct,
            "shortage_count": shortage_count,
            "warning_count": warning_count,
            "critical_count": critical_count,
            "minimum_percentage": min_req,
            "students": student_summaries
        }

    def calculate_department_attendance_summary(
        self,
        department: str,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> Dict[str, Any]:
        \"\"\"
        Calculate authoritative department-level attendance summary across all classes.
        \"\"\"
        classes = (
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
            })
            dept_total_present += c_sum.get("total_credited_units", 0)
            dept_total_eligible += c_sum.get("total_eligible_units", 0)
            dept_student_count += c_sum["student_count"]
            dept_shortage_count += c_sum["shortage_count"]

        dept_pct = _safe_percentage(dept_total_present, dept_total_eligible)

        return {
            "department": department,
            "student_count": dept_student_count,
            "total_eligible_units": dept_total_eligible,
            "total_credited_units": dept_total_present,
            "overall_percentage": dept_pct,
            "shortage_count": dept_shortage_count,
            "classes": class_summaries
        }

    def get_student_shortage_list(
        self,
        class_id: Optional[int] = None,
        department: Optional[str] = None,
        threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        \"\"\"
        Retrieves all students with attendance percentage strictly below the minimum threshold.
        \"\"\"
        thresh = threshold if threshold is not None else self.policy.minimum_percentage
        query = self.db.query(Student).filter(Student.is_deleted == False)
        if class_id is not None:
            query = query.filter(Student.class_id == class_id)
        if department is not None:
            query = query.filter(Student.department == department)

        students = query.order_by(Student.register_number.asc()).all()
        shortage_items = []

        for st in students:
            st_att = self.calculate_student_attendance(st.id)
            if st_att["total"] > 0 and st_att["percentage"] < thresh:
                shortage_items.append({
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
                })

        shortage_items.sort(key=lambda x: x["percentage"])
        return shortage_items
"""

c_norm = content.replace("\r\n", "\n")
c_old_norm = old_counts.replace("\r\n", "\n")
c_new_norm = new_counts.replace("\r\n", "\n")
s_old_norm = old_safe.replace("\r\n", "\n")
s_new_norm = new_safe.replace("\r\n", "\n")

if c_old_norm in c_norm and s_old_norm in c_norm:
    c_norm = c_norm.replace(c_old_norm, c_new_norm)
    c_norm = c_norm.replace(s_old_norm, s_new_norm)
    # Append methods before the end of the class
    c_norm = c_norm + new_methods
    if "\r\n" in content:
        c_norm = c_norm.replace("\n", "\r\n")
    with open("app/engines/policy_engine.py", "w", encoding="utf-8") as f:
        f.write(c_norm)
    print("SUCCESS: app/engines/policy_engine.py patched")
else:
    print(f"ERROR: match failed. counts: {c_old_norm in c_norm}, safe: {s_old_norm in c_norm}")
