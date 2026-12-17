hod_patch = '''@router.get("/reports/attendance/excel")
def download_hod_attendance_excel(
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    class_id: Optional[int] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    target_date = date or date_str or dt_date.today().isoformat()
    content = export_hod_attendance_excel(db, dept, target_date, class_id)
    filename = f"go-On_{dept.replace(' ', '_')}_Attendance_{target_date}.xlsx"
    return RawResponse(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/reports/attendance/pdf")
def download_hod_attendance_pdf(
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    class_id: Optional[int] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    target_date = date or date_str or dt_date.today().isoformat()
    content = export_hod_attendance_pdf(db, dept, target_date, class_id)
    filename = f"go-On_{dept.replace(' ', '_')}_Attendance_{target_date}.pdf"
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
    class_id: Optional[int] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    if format.lower() == "excel" or format.lower() == "xlsx":
        return download_hod_attendance_excel(date=date, date_str=date_str, class_id=class_id, dept=dept, db=db)
    return download_hod_attendance_pdf(date=date, date_str=date_str, class_id=class_id, dept=dept, db=db)


@router.get("/reports/substitutions/excel")
def download_hod_substitutions_excel(
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    content = export_hod_substitutions_excel(db, dept)
    today_str = dt_date.today().isoformat()
    filename = f"go-On_{dept.replace(' ', '_')}_Substitutions_{today_str}.xlsx"
    return RawResponse(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/reports/substitutions/pdf")
def download_hod_substitutions_pdf(
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    content = export_hod_substitutions_pdf(db, dept)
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
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    if format.lower() == "excel" or format.lower() == "xlsx":
        return download_hod_substitutions_excel(dept=dept, db=db)
    return download_hod_substitutions_pdf(dept=dept, db=db)
'''

with open(r"app/api/hod.py", "r", encoding="utf-8") as f:
    text = f.read()

start_marker = '@router.get("/reports/attendance/excel")'
end_marker = '# ─────────────────────────────────────────────────────────────────────────────\n# Module 8'

p1 = text.find(start_marker)
p2 = text.find("# Module 8", p1)
if p2 == -1:
    p2 = text.find("# Module 8 — Support Tickets", p1)

if p1 != -1 and p2 != -1:
    before = text[:p1]
    # find comment preceding module 8
    p_mod8 = text.rfind("# ───", p1, p2)
    after = text[p_mod8 if p_mod8 != -1 else p2:]
    new_text = before + hod_patch + "\n\n" + after
    with open(r"app/api/hod.py", "w", encoding="utf-8", newline="\r\n") as f:
        f.write(new_text)
    print("Successfully patched hod.py")
else:
    print(f"Could not find markers in hod.py: p1={p1}, p2={p2}")
