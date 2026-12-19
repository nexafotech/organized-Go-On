with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Fix 1: regex in generate_next_faculty_id
text = text.replace("r'^FAC0*(\\\\d+)$'", "r'^FAC0*(\\d+)$'")
text = text.replace("r'\\\\d+'", "r'\\d+'")

# Fix 2: import_timetable return dictionary
tt_return_target = """    return {
        "success": len(errors) == 0 and len(created) > 0,
        "dry_run": dry_run,
        "can_import": len(errors) == 0 and len(created) > 0,
        "message": f"Preview: {len(created)} valid, {len(skipped)} skipped, {len(errors)} errors" if dry_run else f"Import complete: {len(created)} imported, {len(skipped)} skipped",
        "imported": len(created) if not dry_run else 0,
        "skipped_existing": len(skipped),
        "conflicts": len(conflicts),
        "total_records": len(items),
        "valid_count": len(created) if not dry_run else len([r for r in preview_records if r["status"] == "VALID"]),
        "error_count": len(errors),
        "errors": errors,
        "warnings": warnings,
        "records": preview_records,
        "categories": categories,
        "fixture_diagnostics": None
    }"""

tt_return_replacement = """    valid_count = len(created) if not dry_run else len([r for r in preview_records if r.get("status") == "VALID"])
    can_import_flag = len(errors) == 0 and (valid_count > 0 or len(skipped) > 0)
    return {
        "success": can_import_flag if dry_run else len(errors) == 0,
        "dry_run": dry_run,
        "can_import": can_import_flag,
        "message": f"Preview: {valid_count} valid, {len(skipped)} skipped, {len(errors)} errors" if dry_run else f"Import complete: {len(created)} imported, {len(skipped)} skipped",
        "imported": len(created) if not dry_run else 0,
        "skipped_existing": len(skipped),
        "conflicts": len(conflicts),
        "total_records": len(items),
        "valid_count": valid_count,
        "error_count": len(errors),
        "errors": errors,
        "warnings": warnings,
        "records": preview_records,
        "categories": categories,
        "fixture_diagnostics": None
    }"""

if tt_return_target in text:
    text = text.replace(tt_return_target, tt_return_replacement, 1)
    print("Fixed import_timetable return.")
else:
    text_norm = text.replace('\r\n', '\n')
    target_norm = tt_return_target.replace('\r\n', '\n')
    if target_norm in text_norm:
        text = text_norm.replace(target_norm, tt_return_replacement, 1)
        print("Fixed import_timetable return with normalized newlines.")
    else:
        print("Warning: tt_return_target not found!")

with open('app/services/college_importer.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("Updated college_importer.py")

# Fix 3: admin_import_college_seed in app/api/admin.py to use savepoint rollback for bundle preview
with open('app/api/admin.py', 'r', encoding='utf-8') as f:
    admin_text = f.read()

# In admin_import_college_seed, if is_dry_run:
# We execute steps in a subtransaction (savepoint) and roll it back!
bundle_preview_target = """        is_dry_run = dry_run
        if payload and isinstance(payload, dict):
            if "dry_run" in payload:
                is_dry_run = bool(payload["dry_run"])
            results = {}"""

bundle_preview_replacement = """        is_dry_run = dry_run
        if payload and isinstance(payload, dict):
            if "dry_run" in payload:
                is_dry_run = bool(payload["dry_run"])
            results = {}
            # If previewing bundle, use a savepoint so dependent relations (periods, classes, subjects, faculty)
            # are temporarily visible for relational validation and then completely rolled back.
            savepoint = None
            if is_dry_run:
                savepoint = db.begin_nested()"""

admin_text = admin_text.replace(bundle_preview_target, bundle_preview_replacement, 1)

# And before return, if savepoint is not None: savepoint.rollback()
rollback_target = """            if not is_dry_run:
                _add_audit(db, current_user.id, "IMPORT_COLLEGE_SEED", f"Imported seed bundle payload: {results}")
                db.commit()

            return {"""

rollback_replacement = """            if savepoint is not None:
                savepoint.rollback()
            elif not is_dry_run:
                _add_audit(db, current_user.id, "IMPORT_COLLEGE_SEED", f"Imported seed bundle payload: {results}")
                db.commit()

            return {"""

admin_text = admin_text.replace(rollback_target, rollback_replacement, 1)

with open('app/api/admin.py', 'w', encoding='utf-8') as f:
    f.write(admin_text)
print("Updated app/api/admin.py savepoint rollback.")
