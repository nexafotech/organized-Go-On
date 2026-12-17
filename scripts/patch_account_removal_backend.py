import sys
import os

def patch_admin_py():
    with open('app/api/admin.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Import remove_user_account
    old_imp = """from app.services.account_deletion_service import (
    get_user_deletion_diagnostics,
    safe_delete_user_account,
    deactivate_user_account,
    reactivate_user_account,
)"""
    new_imp = """from app.services.account_deletion_service import (
    get_user_deletion_diagnostics,
    safe_delete_user_account,
    remove_user_account,
    deactivate_user_account,
    reactivate_user_account,
    clear_student_photos_dir,
)
from app.core.face_index import recognition_index"""
    if old_imp in content:
        content = content.replace(old_imp, new_imp, 1)
        print("Updated imports in app/api/admin.py")

    # 2. Update list_faculty
    old_list_fac = """    query = db.query(Faculty).join(User, Faculty.user_id == User.id).options(
        joinedload(Faculty.user)
    )"""
    new_list_fac = """    query = db.query(Faculty).join(User, Faculty.user_id == User.id).options(
        joinedload(Faculty.user)
    ).filter(Faculty.is_deleted == False, User.is_deleted == False)"""
    if old_list_fac in content:
        content = content.replace(old_list_fac, new_list_fac, 1)
        print("Updated list_faculty in app/api/admin.py")

    # 3. Update list_students
    old_list_stu = """    query = db.query(Student).options(
        joinedload(Student.user),
        joinedload(Student.class_section),
        selectinload(Student.face_embeddings)
    )"""
    new_list_stu = """    query = db.query(Student).options(
        joinedload(Student.user),
        joinedload(Student.class_section),
        selectinload(Student.face_embeddings)
    ).filter(Student.is_deleted == False)"""
    if old_list_stu in content:
        content = content.replace(old_list_stu, new_list_stu, 1)
        print("Updated list_students in app/api/admin.py")

    # 4. Update list_admin_users
    old_list_users = """@router.get("/users", response_model=List[UserAdminOut])
def list_admin_users(
    search: Optional[str] = None,
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    query = db.query(User)"""
    new_list_users = """@router.get("/users", response_model=List[UserAdminOut])
def list_admin_users(
    search: Optional[str] = None,
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    query = db.query(User).filter(User.is_deleted == False)"""
    if old_list_users in content:
        content = content.replace(old_list_users, new_list_users, 1)
        print("Updated list_admin_users in app/api/admin.py")

    # 5. Update get_dashboard_stats counts
    old_dash_counts = """    today_str = get_ist_now().strftime("%Y-%m-%d")

    total_students = db.query(Student).count()
    total_faculty = db.query(Faculty).count()
    total_classes = db.query(ClassSection).count()
    total_subjects = db.query(Subject).count()
    total_timetable_entries = db.query(TimetableEntry).count()"""
    new_dash_counts = """    today_str = get_ist_now().strftime("%Y-%m-%d")

    total_students = db.query(Student).filter(Student.is_deleted == False).count()
    total_faculty = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(Faculty.is_deleted == False, User.is_deleted == False).count()
    total_classes = db.query(ClassSection).count()
    total_subjects = db.query(Subject).count()
    total_timetable_entries = db.query(TimetableEntry).count()"""
    if old_dash_counts in content:
        content = content.replace(old_dash_counts, new_dash_counts, 1)
        print("Updated get_dashboard_stats in app/api/admin.py")

    old_user_counts = """    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active == True).count()"""
    new_user_counts = """    total_users = db.query(User).filter(User.is_deleted == False).count()
    active_users = db.query(User).filter(User.is_active == True, User.is_deleted == False).count()"""
    if old_user_counts in content:
        content = content.replace(old_user_counts, new_user_counts, 1)
        print("Updated user counts in get_dashboard_stats in app/api/admin.py")

    # 6. Update delete_faculty to use remove_user_account
    old_del_faculty_start = """@router.delete("/faculty/{faculty_id}")
def delete_faculty(
    faculty_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
    if not faculty:
        raise HTTPException(status_code=404, detail="Faculty not found")

    # Referential integrity check"""
    
    # We will replace from delete_faculty to return of delete_faculty
    idx = content.find('@router.delete("/faculty/{faculty_id}")')
    if idx != -1:
        end_idx = content.find('@router.get("/students"', idx)
        if end_idx != -1:
            new_del_faculty_block = """@router.delete("/faculty/{faculty_id}")
def delete_faculty(
    faculty_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
    if not faculty:
        raise HTTPException(status_code=404, detail="Faculty not found")

    user = faculty.user or db.query(User).filter(User.id == faculty.user_id).first()
    if user:
        return remove_user_account(db, user, current_user)

    now_utc = datetime.now(timezone.utc)
    db.query(ClassSection).filter(ClassSection.class_advisor_id == faculty.id).update({"class_advisor_id": None})
    db.query(FacultyAssignment).filter(FacultyAssignment.faculty_id == faculty.id).update({"faculty_id": None})
    faculty.is_deleted = True
    faculty.deleted_at = now_utc
    _add_audit(db, current_user.id, "DELETE_FACULTY", f"Removed faculty profile #{faculty.id} ({faculty.full_name})", target=faculty.employee_id)
    db.commit()
    return {"message": f"Faculty '{faculty.full_name}' removed successfully.", "faculty_id": faculty.id}


# ==========================================
# STUDENTS MANAGEMENT
# ==========================================

"""
            content = content[:idx] + new_del_faculty_block + content[end_idx:]
            print("Replaced delete_faculty block in app/api/admin.py")

    # 7. Update delete_student to use remove_user_account
    idx_s = content.find('@router.delete("/students/{student_id}")')
    if idx_s != -1:
        end_idx_s = content.find('@router.get("/classes"', idx_s)
        if end_idx_s != -1:
            new_del_student_block = """@router.delete("/students/{student_id}")
def delete_student(
    student_id: int,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    user = student.user or (db.query(User).filter(User.id == student.user_id).first() if student.user_id else None)
    if user:
        return remove_user_account(db, user, current_user)

    now_utc = datetime.now(timezone.utc)
    student.is_active = False
    student.is_deleted = True
    student.deleted_at = now_utc
    db.query(FaceEmbedding).filter(FaceEmbedding.student_id == student.id).delete(synchronize_session=False)
    clear_student_photos_dir(student.roll_number)
    recognition_index.invalidate(student.class_id)
    _add_audit(db, current_user.id, "DELETE_STUDENT", f"Removed student profile #{student.id} ({student.full_name})", target=student.roll_number)
    db.commit()
    return {"message": f"Student '{student.full_name}' removed successfully.", "student_id": student.id}


# ==========================================
# ACADEMIC STRUCTURE MANAGEMENT
# ==========================================

"""
            content = content[:idx_s] + new_del_student_block + content[end_idx_s:]
            print("Replaced delete_student block in app/api/admin.py")

    with open('app/api/admin.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("app/api/admin.py saved successfully.")

def patch_admin_hod_integration_py():
    with open('app/api/admin_hod_integration.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # Import remove_user_account
    old_imp = "from app.services.account_deletion_service import get_user_deletion_diagnostics, safe_delete_user_account"
    new_imp = "from app.services.account_deletion_service import get_user_deletion_diagnostics, safe_delete_user_account, remove_user_account"
    if old_imp in content:
        content = content.replace(old_imp, new_imp, 1)

    # Update list_hod_accounts to filter User.is_deleted == False
    old_hod_list = """    hods = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.HOD)
        .order_by(User.id.asc())
        .all()
    )"""
    new_hod_list = """    hods = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.HOD, User.is_deleted == False)
        .order_by(User.id.asc())
        .all()
    )"""
    if old_hod_list in content:
        content = content.replace(old_hod_list, new_hod_list, 1)
        print("Updated list_hod_accounts in admin_hod_integration.py")

    # Update list_principal_accounts to filter User.is_deleted == False
    old_prin_list = """    query = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.PRINCIPAL)
    )"""
    new_prin_list = """    query = (
        db.query(User, Faculty)
        .outerjoin(Faculty, Faculty.user_id == User.id)
        .filter(User.role == UserRole.PRINCIPAL, User.is_deleted == False)
    )"""
    if old_prin_list in content:
        content = content.replace(old_prin_list, new_prin_list, 1)
        print("Updated list_principal_accounts in admin_hod_integration.py")

    with open('app/api/admin_hod_integration.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("app/api/admin_hod_integration.py saved successfully.")

def patch_auth_deps_py():
    # 1. Patch auth.py
    with open('app/api/auth.py', 'r', encoding='utf-8') as f:
        auth_code = f.read()

    old_auth_check = """    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled. Contact system administrator.",
        )"""
    new_auth_check = """    if getattr(user, 'is_deleted', False) or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled or has been removed. Contact system administrator.",
        )"""
    if old_auth_check in auth_code:
        auth_code = auth_code.replace(old_auth_check, new_auth_check, 1)
        with open('app/api/auth.py', 'w', encoding='utf-8') as f:
            f.write(auth_code)
        print("Updated login check in app/api/auth.py")

    # 2. Patch deps.py
    with open('app/api/deps.py', 'r', encoding='utf-8') as f:
        deps_code = f.read()

    old_deps_check = """    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account"
        )"""
    new_deps_check = """    if getattr(user, 'is_deleted', False) or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive or removed user account"
        )"""
    if old_deps_check in deps_code:
        deps_code = deps_code.replace(old_deps_check, new_deps_check, 1)
        with open('app/api/deps.py', 'w', encoding='utf-8') as f:
            f.write(deps_code)
        print("Updated get_current_user check in app/api/deps.py")

if __name__ == '__main__':
    patch_admin_py()
    patch_admin_hod_integration_py()
    patch_auth_deps_py()
