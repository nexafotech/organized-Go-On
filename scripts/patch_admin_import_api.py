import os
import sys

def patch():
    file_path = os.path.join("app", "api", "admin.py")
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    target_start = "# ADMIN BULK IMPORT ENDPOINTS"
    idx_start = content.find(target_start)
    if idx_start == -1:
        print("ERROR: Target start marker not found in admin.py")
        sys.exit(1)

    target_end = "@router.post(\"/onboard/class1-students\")"
    idx_end = content.find(target_end, idx_start)
    if idx_end == -1:
        print("ERROR: Target end marker not found in admin.py")
        sys.exit(1)

    new_block = '''# ADMIN BULK IMPORT ENDPOINTS
# ==========================================

from app.services.college_importer import (
    import_students, import_faculty, import_subjects,
    import_class_sections, import_timetable, import_college_seed_bundle,
    ImportValidationError
)

def _extract_import_items_and_dry_run(payload: Any, default_dry_run: bool = False) -> tuple[Any, bool]:
    if isinstance(payload, dict):
        dry_run = bool(payload.get("dry_run", default_dry_run))
        if "items" in payload:
            return payload["items"], dry_run
        return payload, dry_run
    elif isinstance(payload, list):
        return payload, default_dry_run
    return [], default_dry_run

@router.post("/import/students")
def admin_import_students(
    payload: Any = Body(...),
    dry_run: bool = Query(False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    items, is_dry_run = _extract_import_items_and_dry_run(payload, dry_run)
    if not isinstance(items, list):
        raise HTTPException(status_code=400, detail={"message": "Invalid format: expected array of student records"})
    try:
        res = import_students(db, items, dry_run=is_dry_run)
        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_STUDENTS", f"Imported {res['imported']} students, skipped {res['skipped_existing']}")
            db.commit()
        return {
            "success": True,
            "dry_run": is_dry_run,
            "message": f"Preview: {res['valid_count']} valid, {res['skipped_existing']} skipped, {res['error_count']} errors" if is_dry_run else f"Import complete: {res['imported']} imported, {res['skipped_existing']} skipped",
            "imported": res["imported"],
            "skipped_existing": res["skipped_existing"],
            "conflicts": res.get("conflicts", 0),
            "total_records": res.get("total_records", len(items)),
            "valid_count": res.get("valid_count", 0),
            "error_count": res.get("error_count", 0),
            "errors": res.get("errors", []),
            "records": res.get("records", [])
        }
    except ImportValidationError as e:
        raise HTTPException(status_code=400, detail={
            "success": False,
            "dry_run": is_dry_run,
            "message": e.message,
            "errors": e.errors,
            "summary": e.summary
        })

@router.post("/import/faculty")
def admin_import_faculty(
    payload: Any = Body(...),
    dry_run: bool = Query(False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    items, is_dry_run = _extract_import_items_and_dry_run(payload, dry_run)
    if not isinstance(items, list):
        raise HTTPException(status_code=400, detail={"message": "Invalid format: expected array of faculty records"})
    try:
        res = import_faculty(db, items, dry_run=is_dry_run)
        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_FACULTY", f"Imported {res['imported']} faculty, skipped {res['skipped_existing']}")
            db.commit()
        return {
            "success": True,
            "dry_run": is_dry_run,
            "message": f"Preview: {res['valid_count']} valid, {res['skipped_existing']} skipped, {res['error_count']} errors" if is_dry_run else f"Import complete: {res['imported']} imported, {res['skipped_existing']} skipped",
            "imported": res["imported"],
            "skipped_existing": res["skipped_existing"],
            "conflicts": res.get("conflicts", 0),
            "total_records": res.get("total_records", len(items)),
            "valid_count": res.get("valid_count", 0),
            "error_count": res.get("error_count", 0),
            "errors": res.get("errors", []),
            "records": res.get("records", [])
        }
    except ImportValidationError as e:
        raise HTTPException(status_code=400, detail={
            "success": False,
            "dry_run": is_dry_run,
            "message": e.message,
            "errors": e.errors,
            "summary": e.summary
        })

@router.post("/import/subjects")
def admin_import_subjects(
    payload: Any = Body(...),
    dry_run: bool = Query(False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    items, is_dry_run = _extract_import_items_and_dry_run(payload, dry_run)
    if not isinstance(items, list):
        raise HTTPException(status_code=400, detail={"message": "Invalid format: expected array of subject records"})
    try:
        res = import_subjects(db, items, dry_run=is_dry_run)
        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_SUBJECTS", f"Imported {res['imported']} subjects, skipped {res['skipped_existing']}")
            db.commit()
        return {
            "success": True,
            "dry_run": is_dry_run,
            "message": f"Preview: {res['valid_count']} valid, {res['skipped_existing']} skipped, {res['error_count']} errors" if is_dry_run else f"Import complete: {res['imported']} imported, {res['skipped_existing']} skipped",
            "imported": res["imported"],
            "skipped_existing": res["skipped_existing"],
            "conflicts": res.get("conflicts", 0),
            "total_records": res.get("total_records", len(items)),
            "valid_count": res.get("valid_count", 0),
            "error_count": res.get("error_count", 0),
            "errors": res.get("errors", []),
            "records": res.get("records", [])
        }
    except ImportValidationError as e:
        raise HTTPException(status_code=400, detail={
            "success": False,
            "dry_run": is_dry_run,
            "message": e.message,
            "errors": e.errors,
            "summary": e.summary
        })

@router.post("/import/classes")
def admin_import_classes(
    payload: Any = Body(...),
    dry_run: bool = Query(False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    items, is_dry_run = _extract_import_items_and_dry_run(payload, dry_run)
    if not isinstance(items, list):
        raise HTTPException(status_code=400, detail={"message": "Invalid format: expected array of class section records"})
    try:
        res = import_class_sections(db, items, dry_run=is_dry_run)
        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_CLASSES", f"Imported {res['imported']} class sections, skipped {res['skipped_existing']}")
            db.commit()
        return {
            "success": True,
            "dry_run": is_dry_run,
            "message": f"Preview: {res['valid_count']} valid, {res['skipped_existing']} skipped, {res['error_count']} errors" if is_dry_run else f"Import complete: {res['imported']} imported, {res['skipped_existing']} skipped",
            "imported": res["imported"],
            "skipped_existing": res["skipped_existing"],
            "conflicts": res.get("conflicts", 0),
            "total_records": res.get("total_records", len(items)),
            "valid_count": res.get("valid_count", 0),
            "error_count": res.get("error_count", 0),
            "errors": res.get("errors", []),
            "records": res.get("records", [])
        }
    except ImportValidationError as e:
        raise HTTPException(status_code=400, detail={
            "success": False,
            "dry_run": is_dry_run,
            "message": e.message,
            "errors": e.errors,
            "summary": e.summary
        })

@router.post("/import/timetable")
def admin_import_timetable(
    payload: Any = Body(...),
    dry_run: bool = Query(False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    is_dry_run = dry_run
    if isinstance(payload, dict) and "dry_run" in payload:
        is_dry_run = bool(payload["dry_run"])

    try:
        res = import_timetable(db, payload, dry_run=is_dry_run)
        if not is_dry_run:
            _add_audit(db, current_user.id, "IMPORT_TIMETABLE", f"Imported {res['imported']} timetable entries, skipped {res['skipped_existing']}")
            db.commit()

        return {
            "success": res.get("success", True),
            "dry_run": is_dry_run,
            "message": res.get("message", f"Import complete: {res['imported']} imported, {res['skipped_existing']} skipped"),
            "imported": res.get("imported", 0),
            "skipped_existing": res.get("skipped_existing", 0),
            "conflicts": res.get("conflicts", 0),
            "total_records": res.get("total_records", 0),
            "valid_count": res.get("valid_count", 0),
            "error_count": res.get("error_count", 0),
            "errors": res.get("errors", []),
            "warnings": res.get("warnings", []),
            "records": res.get("records", []),
            "fixture_diagnostics": res.get("fixture_diagnostics")
        }
    except ImportValidationError as e:
        raise HTTPException(status_code=400, detail={
            "success": False,
            "dry_run": is_dry_run,
            "message": e.message,
            "errors": e.errors,
            "summary": e.summary
        })

@router.post("/import/college-seed")
def admin_import_college_seed(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    try:
        results = import_college_seed_bundle(db, seed_dir="college_seed")
        _add_audit(db, current_user.id, "IMPORT_COLLEGE_SEED", f"Imported college seed bundle: {results}")
        return {"message": "Successfully imported college seed bundle", "results": results}
    except ImportValidationError as e:
        raise HTTPException(status_code=400, detail={"message": e.message, "errors": e.errors, "summary": e.summary})

'''

    new_content = content[:idx_start] + new_block + content[idx_end:]

    with open(file_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_content)

    print("Successfully patched admin.py import endpoints")

if __name__ == "__main__":
    patch()
