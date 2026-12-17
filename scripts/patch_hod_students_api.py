import sys

def patch_api():
    path = "app/api/hod.py"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update imports
    old_imp = "from app.services.hod_export_service import ("
    idx = content.find(old_imp)
    if idx == -1:
        print("ERROR: old import not found")
        return False
    end_imp = content.find(")", idx) + 1
    new_imp = """from app.services.hod_export_service import (
    build_hod_attendance_dataset,
    build_hod_substitutions_dataset,
    export_hod_attendance_excel,
    export_hod_attendance_pdf,
    export_hod_substitutions_excel,
    export_hod_substitutions_pdf,
    build_hod_students_dataset,
    export_hod_students_excel,
    export_hod_students_pdf,
)"""
    content = content[:idx] + new_imp + content[end_imp:]
    print("Imports updated")

    # 2. Update get_hod_students query and page_size
    old_target = """@router.get("/students")

def get_hod_students(

    class_id: Optional[int] = None,

    search: Optional[str] = None,

    semester: Optional[str] = None,

    shortage_only: bool = False,

    page: int = Query(1, ge=1),

    page_size: int = Query(25, ge=1, le=100),

    dept: str = Depends(get_current_hod_department),

    db: Session = Depends(get_db)

):

    query = (

        db.query(Student)

        .outerjoin(ClassSection, Student.class_id == ClassSection.id)

        .filter(Student.department == dept, Student.is_active == True)

    )"""

    new_target = """@router.get("/students/export/excel")
def download_hod_students_excel(
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    semester: Optional[str] = None,
    shortage_only: bool = False,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    content = export_hod_students_excel(
        db=db,
        department=dept,
        class_id=class_id,
        search=search,
        shortage_only=shortage_only,
        semester=semester
    )
    today_str = dt_date.today().isoformat()
    scope_str = f"Class_{class_id}" if class_id else "All_Classes"
    filename = f"go-On_{dept.replace(' ', '_')}_Students_{scope_str}_{today_str}.xlsx"
    return RawResponse(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/students/export/pdf")
def download_hod_students_pdf(
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    semester: Optional[str] = None,
    shortage_only: bool = False,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    content = export_hod_students_pdf(
        db=db,
        department=dept,
        class_id=class_id,
        search=search,
        shortage_only=shortage_only,
        semester=semester
    )
    today_str = dt_date.today().isoformat()
    scope_str = f"Class_{class_id}" if class_id else "All_Classes"
    filename = f"go-On_{dept.replace(' ', '_')}_Students_{scope_str}_{today_str}.pdf"
    return RawResponse(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/students")
def get_hod_students(
    class_id: Optional[int] = None,
    search: Optional[str] = None,
    semester: Optional[str] = None,
    shortage_only: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(500, ge=1, le=1000),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    query = (
        db.query(Student)
        .outerjoin(ClassSection, Student.class_id == ClassSection.id)
        .filter(Student.department == dept, Student.is_active == True, Student.is_deleted == False)
    )"""

    norm_c = content.replace("\r\n", "\n")
    norm_old = old_target.replace("\r\n", "\n")
    if norm_old not in norm_c:
        print("ERROR: old_target not found in app/api/hod.py")
        return False
    
    norm_c = norm_c.replace(norm_old, new_target, 1)
    final_c = norm_c.replace("\n", "\r\n")

    with open(path, "w", encoding="utf-8") as f:
        f.write(final_c)
    print("app/api/hod.py patched successfully!")
    return True

if __name__ == "__main__":
    if not patch_api():
        sys.exit(1)
