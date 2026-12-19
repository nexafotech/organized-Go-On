with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    text = f.read()

seed_target = """@router.post("/import/college-seed")
def admin_import_college_seed(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    try:
        results = import_college_seed_bundle(db, seed_dir="college_seed")
        _add_audit(db, current_user.id, "IMPORT_COLLEGE_SEED", f"Imported college seed bundle: {results}")
        return {"message": "Successfully imported college seed bundle", "results": results}
    except ImportValidationError as e:
        raise HTTPException(status_code=400, detail={"message": e.message, "errors": e.errors, "summary": e.summary})"""

seed_replacement = """@router.post("/import/college-seed")
def admin_import_college_seed(
    payload: Optional[Dict[str, Any]] = Body(None),
    dry_run: bool = Query(False),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    try:
        is_dry_run = dry_run
        if payload and isinstance(payload, dict):
            if "dry_run" in payload:
                is_dry_run = bool(payload["dry_run"])
            results = {}
            total_records = 0
            valid_count = 0
            imported_count = 0
            skipped_count = 0
            error_count = 0
            all_errors = []
            all_warnings = []
            all_records = []

            # 1. Classes
            classes_data = payload.get("class_sections") or payload.get("classes")
            if classes_data:
                res_cls = import_class_sections(db, classes_data, dry_run=is_dry_run)
                results["class_sections"] = {"imported": res_cls["imported"], "skipped_existing": res_cls["skipped_existing"], "valid": res_cls.get("valid_count", 0)}
                total_records += res_cls.get("total_records", len(classes_data))
                valid_count += res_cls.get("valid_count", 0)
                imported_count += res_cls.get("imported", 0)
                skipped_count += res_cls.get("skipped_existing", 0)
                error_count += res_cls.get("error_count", 0)
                all_errors.extend(res_cls.get("errors", []))
                all_warnings.extend(res_cls.get("warnings", []))
                all_records.extend(res_cls.get("records", []))

            # 2. Periods
            periods_data = payload.get("periods")
            if periods_data:
                from app.services.college_importer import import_periods
                res_p = import_periods(db, periods_data, dry_run=is_dry_run)
                results["periods"] = {"imported": res_p["imported"], "skipped_existing": res_p["skipped_existing"], "valid": res_p.get("valid_count", 0)}
                total_records += res_p.get("total_records", len(periods_data))
                valid_count += res_p.get("valid_count", 0)
                imported_count += res_p.get("imported", 0)
                skipped_count += res_p.get("skipped_existing", 0)
                error_count += res_p.get("error_count", 0)
                all_errors.extend(res_p.get("errors", []))
                all_warnings.extend(res_p.get("warnings", []))
                all_records.extend(res_p.get("records", []))

            # 3. Subjects
            subjects_data = payload.get("subjects")
            if subjects_data:
                res_sub = import_subjects(db, subjects_data, dry_run=is_dry_run)
                results["subjects"] = {"imported": res_sub["imported"], "skipped_existing": res_sub["skipped_existing"], "valid": res_sub.get("valid_count", 0)}
                total_records += res_sub.get("total_records", len(subjects_data))
                valid_count += res_sub.get("valid_count", 0)
                imported_count += res_sub.get("imported", 0)
                skipped_count += res_sub.get("skipped_existing", 0)
                error_count += res_sub.get("error_count", 0)
                all_errors.extend(res_sub.get("errors", []))
                all_warnings.extend(res_sub.get("warnings", []))
                all_records.extend(res_sub.get("records", []))

            # 4. Faculty
            faculty_data = payload.get("faculty")
            if faculty_data:
                res_fac = import_faculty(db, faculty_data, dry_run=is_dry_run)
                results["faculty"] = {"imported": res_fac["imported"], "skipped_existing": res_fac["skipped_existing"], "valid": res_fac.get("valid_count", 0)}
                total_records += res_fac.get("total_records", len(faculty_data))
                valid_count += res_fac.get("valid_count", 0)
                imported_count += res_fac.get("imported", 0)
                skipped_count += res_fac.get("skipped_existing", 0)
                error_count += res_fac.get("error_count", 0)
                all_errors.extend(res_fac.get("errors", []))
                all_warnings.extend(res_fac.get("warnings", []))
                all_records.extend(res_fac.get("records", []))

            # 5. Faculty Assignments
            assignments_data = payload.get("faculty_assignments")
            if assignments_data:
                from app.services.college_importer import import_faculty_assignments
                res_fa = import_faculty_assignments(db, assignments_data, dry_run=is_dry_run)
                results["faculty_assignments"] = {"imported": res_fa["imported"], "skipped_existing": res_fa["skipped_existing"]}
                total_records += res_fa.get("total_records", len(assignments_data))
                imported_count += res_fa.get("imported", 0)
                skipped_count += res_fa.get("skipped_existing", 0)

            # 6. Timetable
            timetable_data = payload.get("timetable") or payload.get("timetable_entries")
            if timetable_data:
                res_tt = import_timetable(db, timetable_data, dry_run=is_dry_run)
                results["timetable"] = {"imported": res_tt["imported"], "skipped_existing": res_tt["skipped_existing"], "valid": res_tt.get("valid_count", 0)}
                total_records += res_tt.get("total_records", len(timetable_data) if isinstance(timetable_data, list) else 0)
                valid_count += res_tt.get("valid_count", 0)
                imported_count += res_tt.get("imported", 0)
                skipped_count += res_tt.get("skipped_existing", 0)
                error_count += res_tt.get("error_count", 0)
                all_errors.extend(res_tt.get("errors", []))
                all_warnings.extend(res_tt.get("warnings", []))
                all_records.extend(res_tt.get("records", []))

            if not is_dry_run:
                _add_audit(db, current_user.id, "IMPORT_COLLEGE_SEED", f"Imported seed bundle payload: {results}")
                db.commit()

            return {
                "success": error_count == 0,
                "dry_run": is_dry_run,
                "can_import": error_count == 0 and (valid_count > 0 or total_records > 0),
                "message": f"Seed bundle preview: {valid_count} valid, {skipped_count} skipped, {error_count} errors" if is_dry_run else f"Seed bundle imported: {imported_count} imported, {skipped_count} skipped",
                "imported": imported_count,
                "skipped_existing": skipped_count,
                "conflicts": 0,
                "total_records": total_records,
                "valid_count": valid_count,
                "error_count": error_count,
                "errors": all_errors,
                "warnings": all_warnings,
                "records": all_records,
                "results": results,
                "categories": {k: v.get("imported", v.get("valid", 0)) for k, v in results.items()}
            }

        results = import_college_seed_bundle(db, seed_dir="college_seed")
        _add_audit(db, current_user.id, "IMPORT_COLLEGE_SEED", f"Imported college seed bundle from disk: {results}")
        return {
            "success": True,
            "dry_run": False,
            "can_import": True,
            "message": "Successfully imported college seed bundle from disk",
            "results": results,
            "imported": sum(v.get("imported", 0) for v in results.values() if isinstance(v, dict)),
            "skipped_existing": sum(v.get("skipped_existing", 0) for v in results.values() if isinstance(v, dict))
        }
    except ImportValidationError as e:
        raise HTTPException(status_code=400, detail={"message": e.message, "errors": e.errors, "summary": e.summary})"""

if seed_target in text:
    text = text.replace(seed_target, seed_replacement, 1)
    print("Replaced admin_import_college_seed successfully.")
else:
    text_norm = text.replace('\r\n', '\n')
    seed_norm = seed_target.replace('\r\n', '\n')
    if seed_norm in text_norm:
        text = text_norm.replace(seed_norm, seed_replacement, 1)
        print("Replaced admin_import_college_seed with normalized newlines.")
    else:
        print("Warning: seed_target not found!")

with open('app/api/admin.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Updated admin_import_college_seed.")
