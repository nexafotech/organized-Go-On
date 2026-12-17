import sys

def patch_hod_api():
    path = "app/api/hod.py"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update import
    old_import = """from app.services.hod_export_service import (

    export_hod_attendance_excel, export_hod_attendance_pdf,

    export_hod_substitutions_excel, export_hod_substitutions_pdf

)"""
    new_import = """from app.services.hod_export_service import (
    build_hod_attendance_dataset,
    build_hod_substitutions_dataset,
    export_hod_attendance_excel,
    export_hod_attendance_pdf,
    export_hod_substitutions_excel,
    export_hod_substitutions_pdf,
)"""

    if old_import not in content:
        # try normalize newlines
        print("Notice: old_import exact string not found, trying normalized search")
        old_pattern = "from app.services.hod_export_service import ("
        start = content.find(old_pattern)
        if start != -1:
            end = content.find(")", start) + 1
            content = content[:start] + new_import + content[end:]
            print("Import successfully replaced via slice")
        else:
            print("ERROR: could not find old import pattern!")
            return False
    else:
        content = content.replace(old_import, new_import)
        print("Import replaced cleanly")

    # 2. Replace Module 7 section
    module_7_start = content.find("# Module 7 — Reports & Exports")
    if module_7_start == -1:
        print("ERROR: Module 7 header not found!")
        return False
    
    module_8_start = content.find("# Module 8 — Department Notifications", module_7_start)
    if module_8_start == -1:
        print("ERROR: Module 8 header not found!")
        return False

    new_module_7 = """# Module 7 — Reports & Exports
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/reports/filter-options")
def get_hod_reports_filter_options(
    class_id: Optional[int] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    \"\"\"Provides available filter choices (classes, years, subjects, faculty, statuses) for HOD's department.\"\"\"
    classes_q = db.query(ClassSection).join(
        Student, Student.class_id == ClassSection.id
    ).filter(
        Student.department == dept,
        Student.is_deleted == False
    ).distinct().order_by(ClassSection.name.asc()).all()

    class_items = [
        {"id": c.id, "name": c.name, "academic_year": c.academic_year or "", "grade_level": c.grade_level or ""}
        for c in classes_q
    ]

    years_set = set()
    for c in classes_q:
        if c.grade_level:
            years_set.add(c.grade_level)
        elif c.academic_year:
            years_set.add(c.academic_year)
    years_list = sorted(list(years_set))
    if not years_list:
        years_list = ["1st Year", "2nd Year", "3rd Year", "4th Year"]

    assigned_q = db.query(FacultyAssignment)
    if class_id:
        assigned_q = assigned_q.filter(FacultyAssignment.class_id == class_id)
    else:
        assigned_q = assigned_q.filter(FacultyAssignment.class_id.in_([c.id for c in classes_q]))
    
    assigned = assigned_q.all()
    subj_ids = list(set([a.subject_id for a in assigned if a.subject_id]))
    subjects_objs = db.query(Subject).filter(Subject.id.in_(subj_ids)).order_by(Subject.name.asc()).all()
    subject_items = [
        {"id": s.id, "name": s.name, "code": s.code or ""}
        for s in subjects_objs
    ]

    faculty_objs = db.query(Faculty).filter(
        Faculty.department == dept,
        Faculty.is_deleted == False
    ).order_by(Faculty.full_name.asc()).all()
    faculty_items = [
        {"id": f.id, "full_name": f.full_name}
        for f in faculty_objs
    ]

    return {
        "department": dept,
        "classes": class_items,
        "years": years_list,
        "subjects": subject_items,
        "faculty": faculty_items,
        "attendance_statuses": ["All Statuses", "Present", "Absent"],
        "substitution_statuses": ["All Statuses", "CONFIRMED", "CANCELLED", "PENDING"]
    }


@router.get("/reports/attendance/preview")
def get_hod_attendance_report_preview(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    date: Optional[str] = None,
    class_id: Optional[int] = None,
    year: Optional[str] = None,
    subject_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    \"\"\"Returns live JSON preview of department attendance report with KPI metrics, class summaries, and logs.\"\"\"
    f_date = from_date or date or "2026-10-24"
    t_date = to_date or f_date
    if t_date < f_date:
        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")
    
    return build_hod_attendance_dataset(
        db=db,
        department=dept,
        from_date=f_date,
        to_date=t_date,
        class_id=class_id,
        year=year,
        subject_id=subject_id,
        faculty_id=faculty_id,
        status=status,
        search=search
    )


@router.get("/reports/substitutions/preview")
def get_hod_substitutions_report_preview(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    \"\"\"Returns live JSON preview of department faculty substitution history.\"\"\"
    if from_date and to_date and to_date < from_date:
        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")
    
    return build_hod_substitutions_dataset(
        db=db,
        department=dept,
        from_date=from_date,
        to_date=to_date,
        class_id=class_id,
        original_faculty_id=original_faculty_id,
        substitute_faculty_id=substitute_faculty_id,
        subject_id=subject_id,
        status=status
    )


@router.get("/reports/attendance/excel")
def download_hod_attendance_excel(
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    year: Optional[str] = None,
    subject_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    f_date = from_date or date or date_str or dt_date.today().isoformat()
    t_date = to_date or f_date
    if t_date < f_date:
        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")

    content = export_hod_attendance_excel(
        db=db,
        department=dept,
        from_date=f_date,
        to_date=t_date,
        class_id=class_id,
        year=year,
        subject_id=subject_id,
        faculty_id=faculty_id,
        status=status,
        search=search
    )
    date_part = f"{f_date}_to_{t_date}" if f_date != t_date else f_date
    filename = f"go-On_{dept.replace(' ', '_')}_Attendance_{date_part}.xlsx"
    return RawResponse(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/reports/attendance/pdf")
def download_hod_attendance_pdf(
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    year: Optional[str] = None,
    subject_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    f_date = from_date or date or date_str or dt_date.today().isoformat()
    t_date = to_date or f_date
    if t_date < f_date:
        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")

    content = export_hod_attendance_pdf(
        db=db,
        department=dept,
        from_date=f_date,
        to_date=t_date,
        class_id=class_id,
        year=year,
        subject_id=subject_id,
        faculty_id=faculty_id,
        status=status,
        search=search
    )
    date_part = f"{f_date}_to_{t_date}" if f_date != t_date else f_date
    filename = f"go-On_{dept.replace(' ', '_')}_Attendance_{date_part}.pdf"
    return RawResponse(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/reports/attendance")
def download_hod_attendance_dispatcher(
    format: str = "pdf",
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    year: Optional[str] = None,
    subject_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    if format.lower() in ("excel", "xlsx"):
        return download_hod_attendance_excel(
            date=date, date_str=date_str, from_date=from_date, to_date=to_date,
            class_id=class_id, year=year, subject_id=subject_id, faculty_id=faculty_id,
            status=status, search=search, dept=dept, db=db
        )
    return download_hod_attendance_pdf(
        date=date, date_str=date_str, from_date=from_date, to_date=to_date,
        class_id=class_id, year=year, subject_id=subject_id, faculty_id=faculty_id,
        status=status, search=search, dept=dept, db=db
    )


@router.get("/reports/substitutions/excel")
def download_hod_substitutions_excel(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    if from_date and to_date and to_date < from_date:
        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")

    content = export_hod_substitutions_excel(
        db=db,
        department=dept,
        from_date=from_date,
        to_date=to_date,
        class_id=class_id,
        original_faculty_id=original_faculty_id,
        substitute_faculty_id=substitute_faculty_id,
        subject_id=subject_id,
        status=status
    )
    today_str = dt_date.today().isoformat()
    filename = f"go-On_{dept.replace(' ', '_')}_Substitutions_{today_str}.xlsx"
    return RawResponse(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/reports/substitutions/pdf")
def download_hod_substitutions_pdf(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    if from_date and to_date and to_date < from_date:
        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")

    content = export_hod_substitutions_pdf(
        db=db,
        department=dept,
        from_date=from_date,
        to_date=to_date,
        class_id=class_id,
        original_faculty_id=original_faculty_id,
        substitute_faculty_id=substitute_faculty_id,
        subject_id=subject_id,
        status=status
    )
    today_str = dt_date.today().isoformat()
    filename = f"go-On_{dept.replace(' ', '_')}_Substitutions_{today_str}.pdf"
    return RawResponse(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/reports/substitutions")
def download_hod_substitutions_dispatcher(
    format: str = "pdf",
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    class_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    if format.lower() in ("excel", "xlsx"):
        return download_hod_substitutions_excel(
            from_date=from_date, to_date=to_date, class_id=class_id,
            original_faculty_id=original_faculty_id, substitute_faculty_id=substitute_faculty_id,
            subject_id=subject_id, status=status, dept=dept, db=db
        )
    return download_hod_substitutions_pdf(
        from_date=from_date, to_date=to_date, class_id=class_id,
        original_faculty_id=original_faculty_id, substitute_faculty_id=substitute_faculty_id,
        subject_id=subject_id, status=status, dept=dept, db=db
    )

"""

    content = content[:module_7_start] + new_module_7 + content[module_8_start:]
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Module 7 updated successfully!")
    return True

if __name__ == "__main__":
    success = patch_hod_api()
    if not success:
        sys.exit(1)
