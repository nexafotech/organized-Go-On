with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update create_faculty
fac_target = """@router.post("/faculty", response_model=FacultyOut, status_code=status.HTTP_201_CREATED)
def create_faculty(
    data: FacultyCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    # 1. Capacity check: MAX_FACULTY = 15"""

fac_replacement = """@router.post("/faculty", response_model=FacultyOut, status_code=status.HTTP_201_CREATED)
def create_faculty(
    data: FacultyCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    # Auto-generate server-side employee_id if missing or requested
    from app.services.college_importer import generate_next_faculty_id
    if not data.employee_id or data.employee_id.strip() in ("", "AUTO", "auto"):
        data.employee_id = generate_next_faculty_id(db, department=data.department)
    if not data.username or data.username.strip() in ("", "AUTO", "auto"):
        data.username = data.employee_id.lower()
    if not data.email:
        data.email = f"{data.username}@college.edu"

    # 1. Capacity check: MAX_FACULTY = 15"""

# 2. Update create_student
stu_target = """@router.post("/students", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(
    data: StudentCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    \"\"\"Creates a student record with server-side capacity check (MAX_STUDENTS=130).\"\"\"
    # 1. Capacity check: MAX_STUDENTS = 130"""

stu_replacement = """@router.post("/students", response_model=StudentOut, status_code=status.HTTP_201_CREATED)
def create_student(
    data: StudentCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    \"\"\"Creates a student record with server-side capacity check (MAX_STUDENTS=130).\"\"\"
    # Auto-generate server-side registration number if missing or requested
    from app.services.college_importer import generate_next_student_registration
    if not data.roll_number or data.roll_number.strip() in ("", "AUTO", "auto"):
        data.roll_number = generate_next_student_registration(db, class_id=data.class_id, department=data.department)
    if not data.email:
        data.email = f"{data.roll_number}@student.college.edu"

    # 1. Capacity check: MAX_STUDENTS = 130"""

# 3. Update admin_import_subjects to handle combined subjects & classes
sub_target = """@router.post("/import/subjects")
def admin_import_subjects(
    payload: Any = Body(...),
    dry_run: bool = Query(False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    items, is_dry_run = _extract_import_items_and_dry_run(payload, dry_run, entity_key="subjects")"""

sub_replacement = """@router.post("/import/subjects")
def admin_import_subjects(
    payload: Any = Body(...),
    dry_run: bool = Query(False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    # Support combined subjects & classes bundle payload
    is_dry_run = dry_run
    if isinstance(payload, dict):
        is_dry_run = bool(payload.get("dry_run", dry_run))
        if "classes" in payload and "subjects" in payload:
            res_cls = import_class_sections(db, payload["classes"], dry_run=is_dry_run)
            res_sub = import_subjects(db, payload["subjects"], dry_run=is_dry_run)
            if not is_dry_run:
                _add_audit(db, current_user.id, "IMPORT_SUBJECTS_AND_CLASSES", f"Imported {res_cls['imported']} classes and {res_sub['imported']} subjects")
                db.commit()
            total_records = res_cls.get("total_records", 0) + res_sub.get("total_records", 0)
            valid_count = res_cls.get("valid_count", 0) + res_sub.get("valid_count", 0)
            imported_count = res_cls.get("imported", 0) + res_sub.get("imported", 0)
            skipped_count = res_cls.get("skipped_existing", 0) + res_sub.get("skipped_existing", 0)
            error_count = res_cls.get("error_count", 0) + res_sub.get("error_count", 0)
            errors = res_cls.get("errors", []) + res_sub.get("errors", [])
            warnings = res_cls.get("warnings", []) + res_sub.get("warnings", [])
            records = res_cls.get("records", []) + res_sub.get("records", [])
            return {
                "success": error_count == 0,
                "dry_run": is_dry_run,
                "can_import": error_count == 0 and valid_count > 0,
                "message": f"Preview: {valid_count} valid, {skipped_count} skipped, {error_count} errors" if is_dry_run else f"Import complete: {imported_count} imported, {skipped_count} skipped",
                "imported": imported_count,
                "skipped_existing": skipped_count,
                "conflicts": res_cls.get("conflicts", 0) + res_sub.get("conflicts", 0),
                "total_records": total_records,
                "valid_count": valid_count,
                "error_count": error_count,
                "errors": errors,
                "warnings": warnings,
                "records": records,
                "categories": {"Classes": len(payload["classes"]), "Subjects": len(payload["subjects"])}
            }
        elif "classes" in payload and "subjects" not in payload:
            return admin_import_classes(payload, dry_run=is_dry_run, current_user=current_user, db=db)

    items, is_dry_run = _extract_import_items_and_dry_run(payload, dry_run, entity_key="subjects")"""

if fac_target in text:
    text = text.replace(fac_target, fac_replacement, 1)
    print("Replaced create_faculty successfully.")
else:
    text_norm = text.replace('\r\n', '\n')
    fac_norm = fac_target.replace('\r\n', '\n')
    if fac_norm in text_norm:
        text = text_norm.replace(fac_norm, fac_replacement, 1)
        print("Replaced create_faculty with normalized newlines.")
    else:
        print("Warning: fac_target not found!")

if stu_target in text:
    text = text.replace(stu_target, stu_replacement, 1)
    print("Replaced create_student successfully.")
else:
    text_norm = text.replace('\r\n', '\n')
    stu_norm = stu_target.replace('\r\n', '\n')
    if stu_norm in text_norm:
        text = text_norm.replace(stu_norm, stu_replacement, 1)
        print("Replaced create_student with normalized newlines.")
    else:
        print("Warning: stu_target not found!")

if sub_target in text:
    text = text.replace(sub_target, sub_replacement, 1)
    print("Replaced admin_import_subjects successfully.")
else:
    text_norm = text.replace('\r\n', '\n')
    sub_norm = sub_target.replace('\r\n', '\n')
    if sub_norm in text_norm:
        text = text_norm.replace(sub_norm, sub_replacement, 1)
        print("Replaced admin_import_subjects with normalized newlines.")
    else:
        print("Warning: sub_target not found!")

with open('app/api/admin.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("app/api/admin.py patched successfully.")
