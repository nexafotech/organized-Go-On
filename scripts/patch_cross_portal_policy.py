import os

# 1. Patch app/api/admin.py
with open("app/api/admin.py", "r", encoding="utf-8") as f:
    admin_code = f.read()

admin_old_import = "from app.engines.policy_engine import get_active_policy"
admin_new_import = "from app.engines.policy_engine import get_active_policy, AttendancePolicyEngine"

admin_old_calc = """        total_att = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == st.id).count()
        present_att = db.query(AttendanceRecord).filter(
            AttendanceRecord.student_id == st.id,
            AttendanceRecord.status.in_(["PRESENT", "LATE"])
        ).count()
        att_pct = round((present_att / total_att * 100), 1) if total_att > 0 else 0.0"""

admin_new_calc = """        engine = AttendancePolicyEngine(db)
        att_summary = engine.calculate_student_attendance(st.id)
        total_att = att_summary["total"]
        present_att = att_summary["present"]
        att_pct = att_summary["percentage"]"""

admin_code = admin_code.replace(admin_old_import, admin_new_import)
admin_code = admin_code.replace(admin_old_calc, admin_new_calc)

with open("app/api/admin.py", "w", encoding="utf-8") as f:
    f.write(admin_code)
print("SUCCESS: app/api/admin.py patched")

# 2. Patch app/api/hod.py
with open("app/api/hod.py", "r", encoding="utf-8") as f:
    hod_code = f.read()

hod_old_import = "from app.models.policy import AttendancePolicy"
hod_new_import = """from app.models.policy import AttendancePolicy
from app.engines.policy_engine import AttendancePolicyEngine, get_active_policy"""

hod_old_shortage1 = """    # 6. Attendance shortage alerts (< 75%)
    policy = db.query(AttendancePolicy).first()
    shortage_thresh = policy.minimum_percentage if policy else 75.0

    all_dept_students = db.query(Student).filter(Student.department == dept, Student.is_active == True).all()
    shortage_count = 0
    for stu in all_dept_students:
        stu_records = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == stu.id).all()
        if stu_records:
            att_present = sum(1 for r in stu_records if r.status in [AttendanceStatus.PRESENT, AttendanceStatus.OD, "PRESENT", "OD"])
            pct = (att_present / len(stu_records)) * 100.0
            if pct < shortage_thresh:
                shortage_count += 1"""

hod_new_shortage1 = """    # 6. Attendance shortage alerts (< policy.minimum_percentage) via authoritative policy engine
    policy_engine = AttendancePolicyEngine(db)
    shortage_thresh = policy_engine.policy.minimum_percentage
    dept_shortages = policy_engine.get_student_shortage_list(department=dept)
    shortage_count = len(dept_shortages)"""

hod_old_students = """    policy = db.query(AttendancePolicy).first()
    shortage_thresh = policy.minimum_percentage if policy else 75.0

    student_items = []
    for s in students:
        recs = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == s.id).all()
        total_cls = len(recs)
        attended_cls = sum(1 for r in recs if r.status in [AttendanceStatus.PRESENT, AttendanceStatus.OD, "PRESENT", "OD"])
        pct = round((attended_cls / total_cls * 100), 1) if total_cls > 0 else 100.0
        is_shortage = pct < shortage_thresh and total_cls > 0

        if shortage_only and not is_shortage:
            continue

        student_items.append({
            "id": s.id,
            "roll_number": s.roll_number,
            "full_name": s.full_name,
            "email": s.email,
            "phone": s.phone,
            "class_id": s.class_id,
            "class_name": s.class_section.name if s.class_section else "—",
            "semester": s.semester,
            "department": s.department,
            "attendance_percentage": pct,
            "total_classes": total_cls,
            "attended_classes": attended_cls,
            "is_shortage": is_shortage,
        })"""

hod_new_students = """    policy_engine = AttendancePolicyEngine(db)
    shortage_thresh = policy_engine.policy.minimum_percentage

    student_items = []
    for s in students:
        st_att = policy_engine.calculate_student_attendance(s.id)
        pct = st_att["percentage"]
        total_cls = st_att["total"]
        attended_cls = st_att["present"]
        is_shortage = pct < shortage_thresh and total_cls > 0

        if shortage_only and not is_shortage:
            continue

        student_items.append({
            "id": s.id,
            "roll_number": s.roll_number,
            "full_name": s.full_name,
            "email": s.email,
            "phone": s.phone,
            "class_id": s.class_id,
            "class_name": s.class_section.name if s.class_section else "—",
            "semester": s.semester,
            "department": s.department,
            "attendance_percentage": pct,
            "total_classes": total_cls,
            "attended_classes": attended_cls,
            "is_shortage": is_shortage,
        })"""

hod_old_shortagelist = """    if threshold is None:
        policy = db.query(AttendancePolicy).first()
        threshold = policy.minimum_percentage if policy else 75.0

    query = db.query(Student).filter(Student.department == dept, Student.is_active == True)
    if class_id:
        query = query.filter(Student.class_id == class_id)

    students = query.all()
    shortage_list = []
    for s in students:
        recs = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == s.id).all()
        total = len(recs)
        if total == 0:
            continue
        attended = sum(1 for r in recs if r.status in [AttendanceStatus.PRESENT, AttendanceStatus.OD, "PRESENT", "OD"])
        pct = round(attended / total * 100, 1)
        if pct < threshold:
            shortage_list.append({
                "id": s.id,
                "roll_number": s.roll_number,
                "full_name": s.full_name,
                "class_name": s.class_section.name if s.class_section else "—",
                "attended": attended,
                "total": total,
                "percentage": pct,
                "deficit": round(threshold - pct, 1),
            })

    shortage_list.sort(key=lambda x: x["percentage"])"""

hod_new_shortagelist = """    policy_engine = AttendancePolicyEngine(db)
    if threshold is None:
        threshold = policy_engine.policy.minimum_percentage

    engine_items = policy_engine.get_student_shortage_list(
        class_id=class_id,
        department=dept,
        threshold=threshold
    )
    shortage_list = []
    for item in engine_items:
        st = db.query(Student).filter(Student.id == item["student_id"]).first()
        shortage_list.append({
            "id": item["student_id"],
            "roll_number": item["register_number"],
            "full_name": item["student_name"],
            "class_name": (st.class_section.name if (st and st.class_section) else "—"),
            "attended": item["present_periods"],
            "total": item["total_periods"],
            "percentage": item["percentage"],
            "deficit": item["shortage_margin"],
        })"""

hod_code = hod_code.replace(hod_old_import, hod_new_import)
hod_code = hod_code.replace(hod_old_shortage1, hod_new_shortage1)
hod_code = hod_code.replace(hod_old_students, hod_new_students)
hod_code = hod_code.replace(hod_old_shortagelist, hod_new_shortagelist)

with open("app/api/hod.py", "w", encoding="utf-8") as f:
    f.write(hod_code)
print("SUCCESS: app/api/hod.py patched")

# 3. Patch app/api/principal.py
with open("app/api/principal.py", "r", encoding="utf-8") as f:
    prin_code = f.read()

prin_old_import = "from app.models.academic import ClassSection, Subject, Period, TimetableEntry, FacultyAssignment"
prin_new_import = """from app.models.academic import ClassSection, Subject, Period, TimetableEntry, FacultyAssignment
from app.engines.policy_engine import AttendancePolicyEngine, get_active_policy"""

prin_old_shortage1 = """    # Important alerts: classes with attendance below 75%
    shortage_classes = []
    classes = db.query(ClassSection).all()
    for cs in classes:
        # compute attendance for class
        class_records = (
            db.query(AttendanceRecord)
            .join(Student, AttendanceRecord.student_id == Student.id)
            .filter(Student.class_id == cs.id)
            .all()
        )
        if class_records:
            pres = sum(1 for r in class_records if r.status in [AttendanceStatus.PRESENT, AttendanceStatus.OD])
            pct = round((pres / len(class_records) * 100), 1)
            if pct < 75.0:
                first_stu = db.query(Student.department).filter(Student.class_id == cs.id, Student.department.isnot(None)).first()
                cs_dept = first_stu[0] if first_stu else "General"
                shortage_classes.append({
                    "class_id": cs.id,
                    "class_name": cs.name,
                    "department": cs_dept,
                    "attendance_rate": pct,
                    "total_records": len(class_records)
                })"""

prin_new_shortage1 = """    # Important alerts: classes with attendance below policy minimum threshold
    policy_engine = AttendancePolicyEngine(db)
    min_thresh = policy_engine.policy.minimum_percentage
    shortage_classes = []
    classes = db.query(ClassSection).all()
    for cs in classes:
        c_sum = policy_engine.calculate_class_attendance_summary(cs.id)
        if c_sum["student_count"] > 0 and c_sum["overall_percentage"] < min_thresh:
            first_stu = db.query(Student.department).filter(Student.class_id == cs.id, Student.department.isnot(None)).first()
            cs_dept = first_stu[0] if first_stu else "General"
            shortage_classes.append({
                "class_id": cs.id,
                "class_name": cs.name,
                "department": cs_dept,
                "attendance_rate": c_sum["overall_percentage"],
                "total_records": c_sum["total_eligible_units"]
            })"""

prin_old_shortage2 = """    # Shortage list (students below 75% overall)
    shortage_students = []
    students = db.query(Student).all()
    for s in students:
        s_recs = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == s.id).all()
        if s_recs:
            p = sum(1 for r in s_recs if r.status in [AttendanceStatus.PRESENT, AttendanceStatus.OD])
            rt = round((p / len(s_recs) * 100), 1)
            if rt < 75.0:
                shortage_students.append({
                    "student_id": s.id,
                    "roll_number": s.roll_number,
                    "full_name": s.full_name,
                    "department": s.department or "General",
                    "attendance_rate": rt,
                    "total_sessions": len(s_recs),
                    "attended_sessions": p,
                })"""

prin_new_shortage2 = """    # Shortage list (students below policy minimum overall)
    policy_engine = AttendancePolicyEngine(db)
    min_thresh = policy_engine.policy.minimum_percentage
    raw_shortage = policy_engine.get_student_shortage_list(threshold=min_thresh)
    shortage_students = [
        {
            "student_id": item["student_id"],
            "roll_number": item["register_number"],
            "full_name": item["student_name"],
            "department": item["department"] or "General",
            "attendance_rate": item["percentage"],
            "total_sessions": item["total_periods"],
            "attended_sessions": item["present_periods"],
        }
        for item in raw_shortage
    ]"""

prin_code = prin_code.replace(prin_old_import, prin_new_import)
prin_code = prin_code.replace(prin_old_shortage1, prin_new_shortage1)
prin_code = prin_code.replace(prin_old_shortage2, prin_new_shortage2)

with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.write(prin_code)
print("SUCCESS: app/api/principal.py patched")
