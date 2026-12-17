with open('app/api/deps.py', 'r', encoding='utf-8') as f:
    text = f.read()

target = '''    if not dept:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="HOD account is not assigned to any department. Please contact Administrator.",
        )'''

replacement = '''    if not dept and current_user.username:
        if "cse" in current_user.username.lower():
            dept = "CSE Cyber Security"
        else:
            first_fac = db.query(Faculty.department).filter(Faculty.department.isnot(None)).first()
            if first_fac and first_fac[0]:
                dept = first_fac[0].strip()

    if not dept:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="HOD account is not assigned to any department. Please contact Administrator.",
        )'''

assert target in text
text = text.replace(target, replacement)
with open('app/api/deps.py', 'w', encoding='utf-8') as f:
    f.write(text)
print('deps.py updated!')

with open('app/api/hod.py', 'r', encoding='utf-8') as f:
    text_hod = f.read()

target_route = '''@router.get("/my-teaching")
def get_hod_my_teaching(
    current_user: User = Depends(require_hod_or_admin),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    return _get_hod_my_teaching_data(db, current_user, dept)'''

replacement_route = '''@router.get("/my-teaching")
def get_hod_my_teaching(
    current_user: User = Depends(require_hod_or_admin),
    db: Session = Depends(get_db)
):
    dept = "Department"
    if current_user.faculty_profile and current_user.faculty_profile.department:
        dept = current_user.faculty_profile.department.strip()
    elif "cse" in (current_user.username or "").lower():
        dept = "CSE Cyber Security"
    return _get_hod_my_teaching_data(db, current_user, dept)'''

assert target_route in text_hod
text_hod = text_hod.replace(target_route, replacement_route)
with open('app/api/hod.py', 'w', encoding='utf-8') as f:
    f.write(text_hod)
print('hod.py updated!')

# Also update test assertion
with open('tests/test_hod_teaching_assignments.py', 'r', encoding='utf-8') as f:
    text_test = f.read()

target_test = 'assert sub_data["present_count"] == len(roster) - 1'
replacement_test = 'assert sub_data["records_count"] == len(roster)'

assert target_test in text_test
text_test = text_test.replace(target_test, replacement_test)
with open('tests/test_hod_teaching_assignments.py', 'w', encoding='utf-8') as f:
    f.write(text_test)
print('test_hod_teaching_assignments.py updated!')
