import os

code_to_append = '''

def get_current_principal_institution_or_admin(
    institution: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db)
) -> str:
    """
    Dependency: returns the authorized institution/college name for Principal or Admin.
    For Principal: strictly derived from database faculty profile (tamper-proof).
    For Admin: accepts optional institution parameter or defaults to Main Campus.
    """
    if current_user.role == UserRole.PRINCIPAL:
        inst = None
        if current_user.faculty_profile and current_user.faculty_profile.department:
            inst = current_user.faculty_profile.department.strip()
        return inst or "Main Campus"
    return institution.strip() if (institution and institution.strip()) else "Main Campus"


def get_current_hod_department_or_admin(
    department: Optional[str] = None,
    current_user: User = Depends(require_hod_or_admin),
    db: Session = Depends(get_db)
) -> str:
    """
    Dependency: returns authorized department name for HOD or Admin.
    For HOD: strictly derived from database faculty profile (tamper-proof).
    For Admin: accepts optional department parameter or falls back to first available department.
    """
    if current_user.role == UserRole.HOD:
        dept = None
        if current_user.faculty_profile and current_user.faculty_profile.department:
            dept = current_user.faculty_profile.department.strip()
        if not dept:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="HOD account is not assigned to any department. Please contact Administrator.",
            )
        return dept
    # Admin
    if department and department.strip():
        return department.strip()
    from app.models.student import Student
    from app.models.user import Faculty
    first_dept = db.query(Student.department).filter(Student.department.isnot(None)).first()
    if first_dept and first_dept[0]:
        return first_dept[0]
    first_fac_dept = db.query(Faculty.department).filter(Faculty.department.isnot(None)).first()
    if first_fac_dept and first_fac_dept[0]:
        return first_fac_dept[0]
    return "CSE Cyber Security"
'''

with open("app/api/deps.py", "r", encoding="utf-8") as f:
    text = f.read()

if "get_current_principal_institution_or_admin" not in text:
    with open("app/api/deps.py", "a", encoding="utf-8") as f:
        f.write(code_to_append)
    print("Successfully patched app/api/deps.py")
else:
    print("Already present")
