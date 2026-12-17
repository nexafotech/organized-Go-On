patch_code = '''
# ── Custom Attendance Report Options, Preview, and Exports ───────────────────

@router.get("/reports/options")
def get_principal_report_options(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    student_depts = [
        d[0] for d in db.query(Student.department)
        .distinct()
        .filter(Student.department.isnot(None), Student.is_deleted == False)
        .all()
    ]
    faculty_depts = [
        d[0] for d in db.query(Faculty.department)
        .join(User, Faculty.user_id == User.id)
        .distinct()
        .filter(Faculty.department.isnot(None), User.is_active == True, User.role.in_([UserRole.FACULTY, UserRole.HOD]))
        .all()
    ]
    depts = sorted(list(set(student_depts) | set(faculty_depts)))

    classes = db.query(ClassSection).order_by(ClassSection.name.asc()).all()
    classes_list = []
    for c in classes:
        first_stu = db.query(Student.department).filter(Student.class_id == c.id, Student.is_deleted == False).first()
        dept_name = first_stu[0] if (first_stu and first_stu[0]) else "General"
        classes_list.append({
            "id": c.id,
            "name": c.name,
            "department": dept_name,
            "grade_level": c.grade_level or c.academic_year or "—",
            "academic_year": c.academic_year or ""
        })

    latest_session = db.query(ClassSession.date).order_by(ClassSession.date.desc()).first()
    default_date = latest_session[0] if latest_session else date_type.today().isoformat()

    return {
        "institution": institution,
        "departments": ["All Departments"] + depts,
        "classes": classes_list,
        "years": ["All Years", "1st Year", "2nd Year", "3rd Year", "4th Year"],
        "statuses": ["All Statuses", "Present", "Absent"],
        "default_from_date": default_date,
        "default_to_date": default_date
    }


@router.get("/reports/custom/preview")
def get_principal_custom_report_preview(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    f_date = from_date or date or date_str or date_type.today().isoformat()
    t_date = to_date or f_date
    return build_custom_attendance_dataset(
        db=db,
        institution=institution,
        from_date=f_date,
        to_date=t_date,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search
    )


@router.get("/reports/custom/excel")
def download_principal_custom_report_excel(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    f_date = from_date or date or date_str or date_type.today().isoformat()
    t_date = to_date or f_date
    content = export_custom_attendance_excel(
        db=db,
        institution=institution,
        from_date=f_date,
        to_date=t_date,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search
    )
    date_tag = f_date if f_date == t_date else f"{f_date}_to_{t_date}"
    dept_tag = f"_{department.replace(' ', '_')}" if department and department != "All Departments" else ""
    filename = f"Custom_Attendance_Report_{institution.replace(' ', '_')}{dept_tag}_{date_tag}.xlsx"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/custom/pdf")
def download_principal_custom_report_pdf(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    f_date = from_date or date or date_str or date_type.today().isoformat()
    t_date = to_date or f_date
    content = export_custom_attendance_pdf(
        db=db,
        institution=institution,
        from_date=f_date,
        to_date=t_date,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search
    )
    date_tag = f_date if f_date == t_date else f"{f_date}_to_{t_date}"
    dept_tag = f"_{department.replace(' ', '_')}" if department and department != "All Departments" else ""
    filename = f"Custom_Attendance_Report_{institution.replace(' ', '_')}{dept_tag}_{date_tag}.pdf"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )
'''

with open("app/api/principal.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update imports
old_import = "from app.services.principal_export_service import (\n    export_college_attendance_excel, export_college_attendance_pdf,\n    export_department_performance_excel, export_department_performance_pdf\n)"
new_import = "from app.services.principal_export_service import (\n    export_college_attendance_excel, export_college_attendance_pdf,\n    export_department_performance_excel, export_department_performance_pdf,\n    build_custom_attendance_dataset, export_custom_attendance_excel, export_custom_attendance_pdf\n)"

if old_import in content:
    content = content.replace(old_import, new_import, 1)

# 2. Insert new endpoints right after Module 5: Reports & Exports
marker = "# Module 5: Reports & Exports\n# ─────────────────────────────────────────────────────────────────────────────\n"
if marker in content and "reports/options" not in content:
    content = content.replace(marker, marker + patch_code + "\n", 1)

with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.write(content)

print("Updated app/api/principal.py successfully!")
