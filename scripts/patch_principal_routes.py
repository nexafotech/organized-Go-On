principal_patch = '''@router.get("/reports/attendance/excel")
@router.get("/reports/college-attendance/excel")
def download_principal_attendance_excel(
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    target_date = date or date_str or date_type.today().isoformat()
    content = export_college_attendance_excel(db, institution, target_date)
    filename = f"College_Attendance_{institution.replace(' ', '_')}_{target_date}.xlsx"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/attendance/pdf")
@router.get("/reports/college-attendance/pdf")
def download_principal_attendance_pdf(
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    target_date = date or date_str or date_type.today().isoformat()
    content = export_college_attendance_pdf(db, institution, target_date)
    filename = f"College_Attendance_{institution.replace(' ', '_')}_{target_date}.pdf"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/attendance")
@router.get("/reports/college-attendance")
def download_principal_attendance_dispatcher(
    format: str = "pdf",
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    if format.lower() == "excel" or format.lower() == "xlsx":
        return download_principal_attendance_excel(date=date, date_str=date_str, current_user=current_user, institution=institution, db=db)
    return download_principal_attendance_pdf(date=date, date_str=date_str, current_user=current_user, institution=institution, db=db)


@router.get("/reports/departments/excel")
@router.get("/reports/department-performance/excel")
def download_principal_departments_excel(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    content = export_department_performance_excel(db, institution)
    filename = f"Department_Oversight_{institution.replace(' ', '_')}.xlsx"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/departments/pdf")
@router.get("/reports/department-performance/pdf")
def download_principal_departments_pdf(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    content = export_department_performance_pdf(db, institution)
    filename = f"Department_Oversight_{institution.replace(' ', '_')}.pdf"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/departments")
@router.get("/reports/department-performance")
def download_principal_departments_dispatcher(
    format: str = "pdf",
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    if format.lower() == "excel" or format.lower() == "xlsx":
        return download_principal_departments_excel(current_user=current_user, institution=institution, db=db)
    return download_principal_departments_pdf(current_user=current_user, institution=institution, db=db)
'''

with open(r"app/api/principal.py", "r", encoding="utf-8") as f:
    text = f.read()

# Check how date is imported in principal.py
import re
start_marker = '@router.get("/reports/attendance/excel")'
end_marker = '# ───'
# Let's see how date is imported
if "from datetime import date as date_type" not in text and "from datetime import " in text:
    text = text.replace("from datetime import ", "from datetime import date as date_type, ")

# Find the block between start_marker and Module 6
p1 = text.find(start_marker)
p2 = text.find("# Module 6: Communication", p1)

if p1 != -1 and p2 != -1:
    before = text[:p1]
    after = text[p2:]
    new_text = before + principal_patch + "\n\n" + after
    with open(r"app/api/principal.py", "w", encoding="utf-8", newline="\r\n") as f:
        f.write(new_text)
    print("Successfully patched principal.py")
else:
    print(f"Could not find markers: p1={p1}, p2={p2}")
