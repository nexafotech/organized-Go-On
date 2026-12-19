with open('app/services/college_importer.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Update import_faculty
fac_target = """        missing_fields = []
        if not employee_id:
            missing_fields.append("employee_id")
        if not email:
            missing_fields.append("email")
        if not username:
            missing_fields.append("username")

        if missing_fields:
            reason = f"Missing required credentials/identifiers: {', '.join(missing_fields)}"
            action = f"Administrator must configure {', '.join(missing_fields)} before provisioning user account."
            errors.append(f"Row {idx+1} ({full_name}): {reason}. {action}")
            preview_records.append({
                "row": idx + 1,
                "identifier": employee_id or "—",
                "login_identifier": username or employee_id or "—",
                "name": full_name or "MISSING",
                "department": department,
                "subjects": subjects,
                "role": "FACULTY",
                "status": "VERIFICATION_REQUIRED" if verification_req else "ERROR",
                "blocking": True,
                "category": "Missing Required Metadata",
                "field": ", ".join(missing_fields),
                "submitted_value": f"full_name='{full_name}', dept='{department}', subjects={subjects}",
                "reason": reason,
                "action_needed": action,
                "credential_status": "UNPROVISIONED",
                "details": f"{reason}. {action}"
            })
            continue"""

fac_replacement = """        auto_generated_id = False
        if not employee_id or employee_id.upper() in ("", "AUTO", "NONE", "NULL"):
            employee_id = generate_next_faculty_id(db, department=department, exclude_set=seen_in_batch)
            auto_generated_id = True

        if not username or username.upper() in ("", "AUTO", "NONE", "NULL"):
            username = employee_id.lower()

        if not email:
            email = f"{username}@college.edu"

        if not full_name:
            full_name = f"Faculty {employee_id}"

        missing_fields = []
        if not full_name:
            missing_fields.append("full_name")

        if missing_fields:
            reason = f"Missing required credentials/identifiers: {', '.join(missing_fields)}"
            action = f"Administrator must configure {', '.join(missing_fields)} before provisioning user account."
            errors.append(f"Row {idx+1} ({full_name}): {reason}. {action}")
            preview_records.append({
                "row": idx + 1,
                "identifier": employee_id,
                "login_identifier": username or employee_id,
                "name": full_name or "MISSING",
                "department": department,
                "subjects": subjects,
                "role": "FACULTY",
                "status": "ERROR",
                "blocking": True,
                "category": "Missing Required Metadata",
                "field": ", ".join(missing_fields),
                "submitted_value": f"full_name='{full_name}', dept='{department}', subjects={subjects}",
                "reason": reason,
                "action_needed": action,
                "credential_status": "UNPROVISIONED",
                "details": f"{reason}. {action}"
            })
            continue"""

# 2. Update import_students
stu_target = """        if not roll_number or not full_name:
            err = f"Row {idx+1}: roll_number and full_name are required"
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "identifier": roll_number or "MISSING",
                "login_identifier": roll_number or "MISSING",
                "name": full_name or "MISSING",
                "class_name": class_name or "Unassigned",
                "role": "STUDENT",
                "status": "ERROR",
                "credential_status": "N/A",
                "details": "roll_number and full_name are required"
            })
            continue"""

stu_replacement = """        if not full_name:
            err = f"Row {idx+1}: full_name is required"
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "identifier": roll_number or "MISSING",
                "login_identifier": roll_number or "MISSING",
                "name": "MISSING",
                "class_name": class_name or "Unassigned",
                "role": "STUDENT",
                "status": "ERROR",
                "credential_status": "N/A",
                "details": "full_name is required"
            })
            continue

        auto_generated_roll = False
        if not roll_number or roll_number.upper() in ("", "AUTO", "NONE", "NULL"):
            # Resolve class id for proper grade prefix if class_name given
            temp_cs_id = class_map.get(class_name) if class_name else None
            roll_number = generate_next_student_registration(
                db, class_id=temp_cs_id, department=department, grade_level=None, exclude_set=seen_in_batch
            )
            auto_generated_roll = True

        if not email:
            email = f"{roll_number}@student.college.edu" """

if fac_target in text:
    text = text.replace(fac_target, fac_replacement, 1)
    print("Replaced faculty block successfully.")
else:
    # Try normalized newlines
    fac_target_norm = fac_target.replace('\r\n', '\n')
    text_norm = text.replace('\r\n', '\n')
    if fac_target_norm in text_norm:
        text = text_norm.replace(fac_target_norm, fac_replacement, 1)
        print("Replaced faculty block with normalized newlines.")
    else:
        print("Warning: fac_target not found!")

if stu_target in text:
    text = text.replace(stu_target, stu_replacement, 1)
    print("Replaced student block successfully.")
else:
    stu_target_norm = stu_target.replace('\r\n', '\n')
    text_norm = text.replace('\r\n', '\n')
    if stu_target_norm in text_norm:
        text = text_norm.replace(stu_target_norm, stu_replacement, 1)
        print("Replaced student block with normalized newlines.")
    else:
        print("Warning: stu_target not found!")

with open('app/services/college_importer.py', 'w', encoding='utf-8') as f:
    f.write(text)
print("college_importer.py patched.")
