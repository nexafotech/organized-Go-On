# Patch app/api/principal.py
with open("app/api/principal.py", "r", encoding="utf-8") as f:
    code = f.read()

code = code.replace(
    "from app.api.deps import require_principal, get_current_principal_institution",
    "from app.api.deps import (\n    require_principal, get_current_principal_institution,\n    require_principal_or_admin, get_current_principal_institution_or_admin\n)"
)

code = code.replace(
    """@router.get("/reports/attendance/excel")
def download_principal_attendance_excel(
    date_str: Optional[str] = None,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):""",
    """@router.get("/reports/attendance/excel")
def download_principal_attendance_excel(
    date_str: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):"""
)

code = code.replace(
    """@router.get("/reports/attendance/pdf")
def download_principal_attendance_pdf(
    date_str: Optional[str] = None,
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):""",
    """@router.get("/reports/attendance/pdf")
def download_principal_attendance_pdf(
    date_str: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):"""
)

code = code.replace(
    """@router.get("/reports/departments/excel")
def download_principal_departments_excel(
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):""",
    """@router.get("/reports/departments/excel")
def download_principal_departments_excel(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):"""
)

code = code.replace(
    """@router.get("/reports/departments/pdf")
def download_principal_departments_pdf(
    current_user: User = Depends(require_principal),
    institution: str = Depends(get_current_principal_institution),
    db: Session = Depends(get_db)
):""",
    """@router.get("/reports/departments/pdf")
def download_principal_departments_pdf(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):"""
)

with open("app/api/principal.py", "w", encoding="utf-8") as f:
    f.write(code)
print("Updated app/api/principal.py")


# Patch app/api/hod.py
with open("app/api/hod.py", "r", encoding="utf-8") as f:
    hcode = f.read()

hcode = hcode.replace(
    "from app.api.deps import get_current_user, require_hod, get_current_hod_department",
    "from app.api.deps import (\n    get_current_user, require_hod, get_current_hod_department,\n    require_hod_or_admin, get_current_hod_department_or_admin\n)"
)

hcode = hcode.replace(
    """@router.get("/reports/attendance/excel")
def download_hod_attendance_excel(
    date: Optional[str] = None,
    class_id: Optional[int] = None,
    dept: str = Depends(get_current_hod_department),
    db: Session = Depends(get_db)
):""",
    """@router.get("/reports/attendance/excel")
def download_hod_attendance_excel(
    date: Optional[str] = None,
    class_id: Optional[int] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):"""
)

hcode = hcode.replace(
    """@router.get("/reports/attendance/pdf")
def download_hod_attendance_pdf(
    date: Optional[str] = None,
    class_id: Optional[int] = None,
    dept: str = Depends(get_current_hod_department),
    db: Session = Depends(get_db)
):""",
    """@router.get("/reports/attendance/pdf")
def download_hod_attendance_pdf(
    date: Optional[str] = None,
    class_id: Optional[int] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):"""
)

hcode = hcode.replace(
    """@router.get("/reports/substitutions/excel")
def download_hod_substitutions_excel(
    dept: str = Depends(get_current_hod_department),
    db: Session = Depends(get_db)
):""",
    """@router.get("/reports/substitutions/excel")
def download_hod_substitutions_excel(
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):"""
)

hcode = hcode.replace(
    """@router.get("/reports/substitutions/pdf")
def download_hod_substitutions_pdf(
    dept: str = Depends(get_current_hod_department),
    db: Session = Depends(get_db)
):""",
    """@router.get("/reports/substitutions/pdf")
def download_hod_substitutions_pdf(
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):"""
)

with open("app/api/hod.py", "w", encoding="utf-8") as f:
    f.write(hcode)
print("Updated app/api/hod.py")
