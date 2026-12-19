import os
import json
import csv
import re
import secrets
from datetime import time, datetime
from typing import List, Dict, Any, Optional, Union, Set, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.user import User, Faculty, UserRole
from app.models.academic import ClassSection, Subject, Period, FacultyAssignment, TimetableEntry
from app.models.student import Student


def _generate_temp_password() -> str:
    """Return a unique, cryptographically random temporary password for imported accounts."""
    return f"GoOn@{secrets.token_urlsafe(12)}"


class ImportValidationError(Exception):
    def __init__(self, message: str, errors: Optional[List[Any]] = None, summary: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.errors = errors or []
        self.summary = summary or {}

def normalize_time_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, time):
        return value.strftime("%H:%M")
    if isinstance(value, datetime):
        return value.time().strftime("%H:%M")
    val_str = str(value).strip()
    parts = val_str.split(":")
    if len(parts) >= 2:
        hh = parts[0].zfill(2)
        mm = parts[1].zfill(2)
        return f"{hh}:{mm}"
    return val_str

def reset_demo_academic_configuration(db: Session) -> Dict[str, int]:
    """
    Development/Test helper to reset unreferenced academic configuration state
    (TimetableEntry, FacultyAssignment, Period, Subject, ClassSection) before official college seed import.
    Does NOT touch users, student profiles, faculty profiles, attendance records,
    class sessions, audit logs, or face embeddings.
    Uses explicit SQL queries against actual foreign key relationships.
    """
    from app.models.attendance import ClassSession

    removed_tt = 0
    removed_fa = 0
    removed_p = 0
    removed_sub = 0
    removed_cs = 0

    try:
        # 1. Timetable Entries (delete if not referenced by ClassSession)
        all_tt = db.query(TimetableEntry).all()
        for tt in all_tt:
            sess_ref = db.query(ClassSession).filter(ClassSession.timetable_entry_id == tt.id).first()
            if not sess_ref:
                db.delete(tt)
                removed_tt += 1
        db.flush()

        # 2. Faculty Assignments (delete if not referenced by TimetableEntry)
        all_fa = db.query(FacultyAssignment).all()
        for fa in all_fa:
            tt_ref = db.query(TimetableEntry).filter(TimetableEntry.assignment_id == fa.id).first()
            if not tt_ref:
                db.delete(fa)
                removed_fa += 1
        db.flush()

        # 3. Periods (delete if not referenced by TimetableEntry)
        all_p = db.query(Period).all()
        for p in all_p:
            tt_ref = db.query(TimetableEntry).filter(TimetableEntry.period_id == p.id).first()
            if not tt_ref:
                db.delete(p)
                removed_p += 1
        db.flush()

        # 4. Subjects (delete if not referenced by FacultyAssignment)
        all_sub = db.query(Subject).all()
        for sub in all_sub:
            fa_ref = db.query(FacultyAssignment).filter(FacultyAssignment.subject_id == sub.id).first()
            if not fa_ref:
                db.delete(sub)
                removed_sub += 1
        db.flush()

        # 5. Class Sections (delete if not referenced by Student or FacultyAssignment)
        all_cs = db.query(ClassSection).all()
        for cs in all_cs:
            st_ref = db.query(Student).filter(Student.class_id == cs.id).first()
            fa_ref = db.query(FacultyAssignment).filter(FacultyAssignment.class_id == cs.id).first()
            if not st_ref and not fa_ref:
                db.delete(cs)
                removed_cs += 1
        db.flush()

    except Exception:
        db.rollback()
        raise

    return {
        "removed_timetable": removed_tt,
        "removed_assignments": removed_fa,
        "removed_periods": removed_p,
        "removed_subjects": removed_sub,
        "removed_classes": removed_cs
    }

def import_class_sections(db: Session, items: List[Dict[str, Any]], dry_run: bool = False) -> Dict[str, Any]:
    errors = []
    created = []
    skipped = []
    preview_records = []
    seen_in_batch = set()

    for idx, item in enumerate(items):
        name = item.get("name", "").strip()
        grade_level = item.get("grade_level", "").strip() or "Default"
        academic_year = item.get("academic_year", "").strip() or "2026-2027"

        if not name:
            err = f"Row {idx+1}: Class section name is required"
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "name": "",
                "grade_level": grade_level,
                "academic_year": academic_year,
                "status": "ERROR",
                "details": "Class section name is required"
            })
            continue

        if name in seen_in_batch:
            err = f"Row {idx+1}: Duplicate class section name '{name}' in input batch"
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "name": name,
                "grade_level": grade_level,
                "academic_year": academic_year,
                "status": "ERROR",
                "details": "Duplicate in batch"
            })
            continue
        seen_in_batch.add(name)

        existing = db.query(ClassSection).filter(ClassSection.name == name).first()
        if existing:
            if existing.grade_level == grade_level and existing.academic_year == academic_year:
                skipped.append(existing)
                preview_records.append({
                    "row": idx + 1,
                    "name": name,
                    "grade_level": grade_level,
                    "academic_year": academic_year,
                    "status": "SKIPPED",
                    "details": "Identical class section already exists in database"
                })
                continue
            else:
                err = f"Row {idx+1}: Class section '{name}' already exists with conflicting details (existing: {existing.grade_level}/{existing.academic_year}, input: {grade_level}/{academic_year})"
                errors.append(err)
                preview_records.append({
                    "row": idx + 1,
                    "name": name,
                    "grade_level": grade_level,
                    "academic_year": academic_year,
                    "status": "ERROR",
                    "details": "Conflicting existing record"
                })
                continue

        cs = ClassSection(
            name=name,
            grade_level=grade_level,
            academic_year=academic_year
        )
        if not dry_run:
            db.add(cs)
        created.append(cs)
        preview_records.append({
            "row": idx + 1,
            "name": name,
            "grade_level": grade_level,
            "academic_year": academic_year,
            "status": "VALID" if dry_run else "CREATED",
            "details": f"Class section '{name}' ready to provision" if dry_run else f"Class section '{name}' created"
        })

    if errors and not dry_run:
        db.rollback()
        raise ImportValidationError("Class sections import failed validation", errors)

    if not dry_run:
        db.flush()

    return {
        "imported": len(created) if not dry_run else 0,
        "skipped_existing": len(skipped),
        "total_records": len(items),
        "valid_count": len(created),
        "error_count": len(errors),
        "errors": errors,
        "records": preview_records
    }

def import_periods(db: Session, items: List[Dict[str, Any]], dry_run: bool = False) -> Dict[str, Any]:
    errors = []
    created = []
    skipped = []
    preview_records = []
    seen_in_batch = set()

    for idx, item in enumerate(items):
        period_number = item.get("period_number")
        name = item.get("name", "").strip()
        start_time = item.get("start_time", "").strip()
        end_time = item.get("end_time", "").strip()

        if period_number is None:
            err = f"Row {idx+1}: period_number is required"
            errors.append(err)
            preview_records.append({"row": idx + 1, "period_number": None, "status": "ERROR", "details": "period_number required"})
            continue

        if period_number in seen_in_batch:
            err = f"Row {idx+1}: Duplicate period_number {period_number} in input batch"
            errors.append(err)
            preview_records.append({"row": idx + 1, "period_number": period_number, "status": "ERROR", "details": "Duplicate in batch"})
            continue
        seen_in_batch.add(period_number)

        existing = db.query(Period).filter(Period.period_number == period_number).first()
        if existing:
            existing_start_norm = normalize_time_value(existing.start_time)
            input_start_norm = normalize_time_value(start_time)
            existing_end_norm = normalize_time_value(existing.end_time)
            input_end_norm = normalize_time_value(end_time)

            same_start = existing_start_norm == input_start_norm
            same_end = existing_end_norm == input_end_norm
            same_name = not name or existing.name == name

            if same_start and same_end and same_name:
                skipped.append(existing)
                preview_records.append({"row": idx + 1, "period_number": period_number, "name": existing.name, "status": "SKIPPED", "details": "Identical period already exists"})
                continue
            else:
                err = f"Row {idx+1}: Period {period_number} conflict: existing '{existing.name}' ({existing_start_norm}-{existing_end_norm}) vs input '{name}' ({input_start_norm}-{input_end_norm})"
                errors.append(err)
                preview_records.append({"row": idx + 1, "period_number": period_number, "status": "ERROR", "details": "Conflict with existing period"})
                continue

        p = Period(
            period_number=period_number,
            name=name or f"Period {period_number}",
            start_time=start_time,
            end_time=end_time
        )
        if not dry_run:
            db.add(p)
        created.append(p)
        preview_records.append({
            "row": idx + 1,
            "period_number": period_number,
            "name": p.name,
            "start_time": start_time,
            "end_time": end_time,
            "status": "VALID" if dry_run else "CREATED",
            "details": f"Period {period_number} ready" if dry_run else f"Period {period_number} created"
        })

    if errors and not dry_run:
        db.rollback()
        raise ImportValidationError("Periods import failed validation", errors)

    if not dry_run:
        db.flush()

    return {
        "imported": len(created) if not dry_run else 0,
        "skipped_existing": len(skipped),
        "total_records": len(items),
        "valid_count": len(created),
        "error_count": len(errors),
        "errors": errors,
        "records": preview_records
    }

def import_subjects(db: Session, items: List[Dict[str, Any]], dry_run: bool = False) -> Dict[str, Any]:
    errors = []
    warnings = []
    created = []
    skipped = []
    preview_records = []
    seen_in_batch = set()

    for idx, item in enumerate(items):
        code = (item.get("code") or item.get("subject_code") or "").strip()
        subject_code_alt = (item.get("subject_code") or "").strip() if item.get("code") else ""
        name = (item.get("name") or "").strip()
        faculty_name = (item.get("faculty_name") or "").strip()
        credits = item.get("credits")
        hours = item.get("hours")
        department = (item.get("department") or "").strip()
        verification_req = bool(item.get("verification_required"))

        if not code or not name:
            missing = []
            if not code: missing.append("code")
            if not name: missing.append("name")
            reason = f"Both subject code and name are required (missing: {', '.join(missing)})"
            action = "Provide a valid subject code and descriptive subject name."
            errors.append(f"Row {idx+1}: {reason}")
            preview_records.append({
                "row": idx + 1,
                "code": code or "—",
                "subject_code": subject_code_alt or code or "—",
                "name": name or "—",
                "department": department or "—",
                "faculty_name": faculty_name or "—",
                "credits": credits,
                "status": "ERROR",
                "blocking": True,
                "category": "Missing Required Metadata",
                "field": ", ".join(missing),
                "submitted_value": str(item),
                "reason": reason,
                "action_needed": action,
                "details": f"{reason}. {action}"
            })
            continue

        if code in seen_in_batch:
            reason = f"Duplicate subject code '{code}' in input batch"
            action = "Ensure each subject has a unique code."
            errors.append(f"Row {idx+1}: {reason}")
            preview_records.append({
                "row": idx + 1,
                "code": code,
                "subject_code": subject_code_alt or code,
                "name": name,
                "department": department or "—",
                "faculty_name": faculty_name or "—",
                "credits": credits,
                "status": "ERROR",
                "blocking": True,
                "category": "Duplicate Records",
                "field": "code",
                "submitted_value": code,
                "reason": reason,
                "action_needed": action,
                "details": f"{reason}. {action}"
            })
            continue
        seen_in_batch.add(code)

        existing = db.query(Subject).filter(Subject.code == code).first()
        if existing:
            if existing.name == name:
                skipped.append(existing)
                preview_records.append({
                    "row": idx + 1,
                    "code": code,
                    "subject_code": subject_code_alt or code,
                    "name": name,
                    "department": department or "—",
                    "faculty_name": faculty_name or "—",
                    "credits": credits,
                    "status": "SKIPPED",
                    "blocking": False,
                    "category": "Existing Records",
                    "field": "code",
                    "submitted_value": code,
                    "reason": "Identical subject already exists in catalog",
                    "action_needed": "None (record safely skipped).",
                    "details": "Identical subject already exists"
                })
                continue
            else:
                reason = f"Subject code '{code}' already exists with conflicting name ('{existing.name}' vs '{name}')"
                action = "Update existing subject name or use a unique subject code."
                errors.append(f"Row {idx+1}: {reason}")
                preview_records.append({
                    "row": idx + 1,
                    "code": code,
                    "subject_code": subject_code_alt or code,
                    "name": name,
                    "department": department or "—",
                    "faculty_name": faculty_name or "—",
                    "credits": credits,
                    "status": "CONFLICT",
                    "blocking": True,
                    "category": "Duplicate Records",
                    "field": "code / name",
                    "submitted_value": f"code='{code}', name='{name}'",
                    "reason": reason,
                    "action_needed": action,
                    "details": "Name conflict with existing subject"
                })
                continue

        # Check faculty reference if specified
        fac_note = ""
        if faculty_name and faculty_name != "All Faculty":
            fac_names = [n.strip() for n in re.split(r"[/,]|(?:\band\b)", faculty_name) if n.strip()]
            found_facs = []
            for fn in fac_names:
                f_db = db.query(Faculty).filter(
                    or_(
                        Faculty.full_name.ilike(f"%{fn.split()[-1]}%"),
                        Faculty.full_name.ilike(f"%{fn}%")
                    )
                ).first()
                if f_db:
                    found_facs.append(f_db.full_name)
            if not found_facs:
                warnings.append(f"Row {idx+1}: Assigned faculty '{faculty_name}' is not yet provisioned in database.")
                fac_note = f" (Faculty '{faculty_name}' pending provisioning)"
            else:
                fac_note = f" (Assigned to {', '.join(found_facs)})"

        desc = f"{name} ({subject_code_alt})" if subject_code_alt else name
        if department:
            desc = f"{desc} | Dept: {department}"

        s = Subject(code=code, name=name, description=desc)
        if not dry_run:
            db.add(s)
        created.append(s)
        preview_records.append({
            "row": idx + 1,
            "code": code,
            "subject_code": subject_code_alt or code,
            "name": name,
            "department": department or "—",
            "faculty_name": faculty_name or "—",
            "credits": credits,
            "status": "VALID" if dry_run else "CREATED",
            "blocking": False,
            "category": "Valid Records",
            "field": "—",
            "submitted_value": f"code='{code}', name='{name}'",
            "reason": "—",
            "action_needed": "—",
            "details": f"Subject '{code}' verified{fac_note}" if dry_run else f"Subject '{code}' created in catalog{fac_note}"
        })

    if errors and not dry_run:
        db.rollback()
        raise ImportValidationError("Subjects import failed validation", errors)

    if not dry_run:
        db.flush()

    categories = {}
    for r in preview_records:
        if r.get("blocking") or r.get("status") in ("ERROR", "CONFLICT", "VERIFICATION_REQUIRED"):
            cat = r.get("category", "General Errors")
            categories[cat] = categories.get(cat, 0) + 1

    return {
        "imported": len(created) if not dry_run else 0,
        "skipped_existing": len(skipped),
        "total_records": len(items),
        "valid_count": len(created),
        "error_count": len(errors),
        "errors": errors,
        "warnings": warnings,
        "records": preview_records,
        "categories": categories
    }


def generate_next_faculty_id(db: Session, department: Optional[str] = None, exclude_set: Optional[Set[str]] = None) -> str:
    """
    Safely generates the next sequential Faculty Employee ID following institutional conventions.
    Inspects existing Faculty.employee_id and User.login_identifier matching '^FAC0*(\\d+)$'.
    If existing IDs use 2 digits (e.g. FAC01..FAC08), continues with 2 digits (FAC09, FAC10...).
    If existing IDs use 3 digits (e.g. FAC001) or table is empty, uses 3 digits.
    Guarantees uniqueness against Faculty and User records.
    """
    used = set(exclude_set or set())
    for f in db.query(Faculty.employee_id).all():
        if f[0]:
            used.add(f[0].strip().upper())
    for u in db.query(User.login_identifier).filter(User.login_identifier.isnot(None)).all():
        if u[0]:
            used.add(u[0].strip().upper())

    fac_matches = []
    has_3_digit = False
    for emp_id in used:
        m = re.match(r'^FAC0*(\d+)$', emp_id, re.IGNORECASE)
        if m:
            num = int(m.group(1))
            raw_digits = re.search(r'\d+', emp_id).group(0)
            if len(raw_digits) >= 3:
                has_3_digit = True
            fac_matches.append(num)

    if fac_matches:
        next_num = max(fac_matches) + 1
        width = 3 if (has_3_digit or next_num >= 100) else 2
    else:
        next_num = 1
        width = 3

    while True:
        candidate = f"FAC{next_num:0{width}d}"
        if candidate.upper() not in used:
            if not db.query(Faculty).filter(Faculty.employee_id == candidate).first() and \
               not db.query(User).filter((User.username == candidate) | (User.login_identifier == candidate)).first():
                return candidate
        next_num += 1
        if next_num >= 100 and width < 3:
            width = 3


def generate_next_student_registration(
    db: Session,
    class_id: Optional[int] = None,
    department: Optional[str] = None,
    grade_level: Optional[str] = None,
    exclude_set: Optional[Set[str]] = None
) -> str:
    """
    Safely generates the next sequential Student Registration / Roll Number.
    Follows institutional 12-digit convention:
    - 7210: College code
    - 25 / 24 / 26: Admission year based on grade level (II Year = 25, III Year = 24, I Year = 26)
    - 149: Department code (149 = Cyber Security / CSE)
    - xxx: 3-digit student sequence (001, 002, ...)
    If class has existing students with a prefix, adopts that prefix.
    If no prefix can be derived, defaults to 721000000xxx.
    """
    used = set(exclude_set or set())
    for s in db.query(Student.roll_number).all():
        if s[0]:
            used.add(s[0].strip())
    for u in db.query(User.username).all():
        if u[0]:
            used.add(u[0].strip())

    prefix = None
    if class_id:
        cs = db.query(ClassSection).filter(ClassSection.id == class_id).first()
        if cs:
            class_students = db.query(Student.roll_number).filter(Student.class_id == class_id).all()
            for cs_roll in class_students:
                if cs_roll[0] and len(cs_roll[0]) == 12 and cs_roll[0].startswith("7210"):
                    prefix = cs_roll[0][:9]
                    break
            if not prefix:
                grade = (cs.grade_level or cs.name or "").upper()
                year_code = "25" if "II" in grade else ("24" if "III" in grade else ("26" if "I" in grade else "23"))
                dept_code = "149"
                prefix = f"7210{year_code}{dept_code}"

    if not prefix:
        all_rolls = [r for r in used if len(r) == 12 and r.startswith("7210") and r.isdigit()]
        if all_rolls:
            from collections import Counter
            prefix_counts = Counter(r[:9] for r in all_rolls)
            prefix = prefix_counts.most_common(1)[0][0]
        else:
            prefix = "721000000"

    seq_nums = []
    for r in used:
        if r.startswith(prefix) and len(r) == 12:
            suffix_str = r[len(prefix):]
            if suffix_str.isdigit():
                val = int(suffix_str)
                if val < 300:
                    seq_nums.append(val)

    next_seq = max(seq_nums) + 1 if seq_nums else 1

    while True:
        candidate = f"{prefix}{next_seq:03d}"
        if candidate not in used:
            if not db.query(Student).filter(Student.roll_number == candidate).first() and \
               not db.query(User).filter(User.username == candidate).first():
                return candidate
        next_seq += 1


def import_faculty(db: Session, items: List[Dict[str, Any]], dry_run: bool = False) -> Dict[str, Any]:
    errors = []
    warnings = []
    created = []
    skipped = []
    preview_records = []
    seen_in_batch = set()
    current_faculty_count = db.query(Faculty).count()

    existing_users = {u.username: u for u in db.query(User).all()}
    existing_fac = {f.employee_id: f for f in db.query(Faculty).all()}
    existing_emails = {u.email: u.id for u in db.query(User).filter(User.email.isnot(None)).all()}
    pw_cache: Dict[str, str] = {}

    for idx, item in enumerate(items):
        username = (item.get("username") or "").strip()
        email = (item.get("email") or "").strip()
        employee_id = (item.get("employee_id") or "").strip()
        full_name = (item.get("full_name") or "").strip() or username
        department = (item.get("department") or "").strip() or "General"
        phone = (item.get("phone") or item.get("mobile") or item.get("mobile_number") or item.get("phone_number") or "").strip() or None
        password = item.get("password") or _generate_temp_password()
        verification_req = bool(item.get("verification_required"))
        subjects = item.get("subjects", [])

        auto_generated_id = False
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
            continue

        if username in seen_in_batch or employee_id in seen_in_batch:
            reason = f"Duplicate username '{username}' or employee_id '{employee_id}' in input batch"
            action = "Ensure each faculty member has a unique username and employee ID."
            errors.append(f"Row {idx+1}: {reason}")
            preview_records.append({
                "row": idx + 1,
                "identifier": employee_id,
                "login_identifier": employee_id,
                "name": full_name,
                "department": department,
                "subjects": subjects,
                "role": "FACULTY",
                "status": "ERROR",
                "blocking": True,
                "category": "Duplicate Records",
                "field": "username / employee_id",
                "submitted_value": f"username='{username}', employee_id='{employee_id}'",
                "reason": reason,
                "action_needed": action,
                "credential_status": "N/A",
                "details": f"{reason}. {action}"
            })
            continue
        seen_in_batch.add(username)
        seen_in_batch.add(employee_id)

        existing_user = existing_users.get(username)
        existing_faculty = existing_fac.get(employee_id)

        if existing_user or existing_faculty:
            if existing_user and existing_faculty and existing_user.id == existing_faculty.user_id:
                if existing_user.email == email and existing_faculty.full_name == full_name:
                    skipped.append(existing_faculty)
                    preview_records.append({
                        "row": idx + 1,
                        "identifier": employee_id,
                        "login_identifier": employee_id,
                        "name": full_name,
                        "department": department,
                        "subjects": subjects,
                        "role": "FACULTY",
                        "status": "SKIPPED",
                        "blocking": False,
                        "category": "Existing Records",
                        "field": "employee_id",
                        "submitted_value": employee_id,
                        "reason": f"Identical faculty account already provisioned (User #{existing_user.id})",
                        "action_needed": "None (record safely skipped).",
                        "credential_status": "EXISTING_ACCOUNT",
                        "details": f"Identical faculty account already provisioned (User #{existing_user.id})"
                    })
                    continue
            err = f"Row {idx+1}: Faculty '{username}' / '{employee_id}' already exists with conflicting details"
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "identifier": employee_id,
                "login_identifier": employee_id,
                "name": full_name,
                "department": department,
                "subjects": subjects,
                "role": "FACULTY",
                "status": "CONFLICT",
                "blocking": True,
                "category": "Duplicate Records",
                "field": "username / employee_id",
                "submitted_value": f"username='{username}', employee_id='{employee_id}'",
                "reason": "Conflict with existing user or faculty identifier in database",
                "action_needed": "Use a distinct employee ID or update the existing account.",
                "credential_status": "N/A",
                "details": "Conflict with existing user or faculty identifier"
            })
            continue

        if current_faculty_count + len(created) + 1 > settings.MAX_FACULTY:
            err = f"Maximum faculty capacity of {settings.MAX_FACULTY} has been reached."
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "identifier": employee_id,
                "login_identifier": employee_id,
                "name": full_name,
                "department": department,
                "subjects": subjects,
                "role": "FACULTY",
                "status": "ERROR",
                "blocking": True,
                "category": "System Capacity Limit",
                "field": "capacity",
                "submitted_value": str(settings.MAX_FACULTY),
                "reason": err,
                "action_needed": "Contact system administrator to increase faculty license/capacity limit.",
                "credential_status": "N/A",
                "details": err
            })
            break

        if not dry_run:
            if password not in pw_cache:
                pw_cache[password] = get_password_hash(password)
            hashed_pw = pw_cache[password]

            user = User(
                username=username,
                email=email,
                hashed_password=hashed_pw,
                role=UserRole.FACULTY,
                is_active=True,
                force_password_change=True,
                login_identifier=employee_id
            )
            db.add(user)
            db.flush()

            fac = Faculty(
                user_id=user.id,
                employee_id=employee_id,
                full_name=full_name,
                department=department,
                phone=phone
            )
            db.add(fac)
            created.append(fac)

            existing_users[username] = user
            existing_fac[employee_id] = fac
            if email:
                existing_emails[email] = user.id

        preview_records.append({
            "row": idx + 1,
            "identifier": employee_id,
            "login_identifier": employee_id,
            "name": full_name,
            "department": department,
            "subjects": subjects,
            "role": "FACULTY",
            "status": "VALID" if dry_run else "CREATED",
            "blocking": False,
            "category": "Valid Records",
            "field": "—",
            "submitted_value": f"username='{username}', employee_id='{employee_id}'",
            "reason": "—",
            "action_needed": "—",
            "credential_status": "TEMPORARY_PASSWORD_ACTIVE",
            "details": f"Faculty account verified (Login ID: {employee_id})" if dry_run else f"Account successfully provisioned for {full_name} (Login ID: {employee_id})"
        })

    if errors and not dry_run:
        db.rollback()
        raise ImportValidationError("Faculty import failed validation", errors)

    if not dry_run:
        db.flush()

    categories = {}
    for r in preview_records:
        if r.get("blocking") or r.get("status") in ("ERROR", "CONFLICT", "VERIFICATION_REQUIRED"):
            cat = r.get("category", "General Errors")
            categories[cat] = categories.get(cat, 0) + 1

    return {
        "imported": len(created) if not dry_run else 0,
        "skipped_existing": len(skipped),
        "total_records": len(items),
        "valid_count": len(created) if not dry_run else len([r for r in preview_records if r["status"] == "VALID"]),
        "error_count": len(errors),
        "errors": errors,
        "warnings": warnings,
        "records": preview_records,
        "categories": categories
    }

def import_faculty_assignments(db: Session, items: List[Dict[str, Any]], dry_run: bool = False) -> Dict[str, Any]:
    errors = []
    created = []
    skipped = []
    skipped_unassigned = []
    preview_records = []

    for idx, item in enumerate(items):
        class_name = item.get("class_name", "").strip()
        subject_code = item.get("subject_code", "").strip()
        faculty_username = item.get("faculty_username")

        cs = db.query(ClassSection).filter(ClassSection.name == class_name).first()
        if not cs:
            err = f"Row {idx+1}: Class Section '{class_name}' not found"
            errors.append(err)
            preview_records.append({"row": idx + 1, "class_name": class_name, "subject_code": subject_code, "status": "ERROR", "details": err})
            continue

        sub = db.query(Subject).filter(Subject.code == subject_code).first()
        if not sub:
            err = f"Row {idx+1}: Subject '{subject_code}' not found"
            errors.append(err)
            preview_records.append({"row": idx + 1, "class_name": class_name, "subject_code": subject_code, "status": "ERROR", "details": err})
            continue

        fac = None
        if faculty_username:
            user = db.query(User).filter(User.username == faculty_username).first()
            if user:
                fac = db.query(Faculty).filter(Faculty.user_id == user.id).first()

            if not fac:
                err = f"Row {idx+1}: Faculty '{faculty_username}' not found"
                errors.append(err)
                preview_records.append({"row": idx + 1, "class_name": class_name, "subject_code": subject_code, "status": "ERROR", "details": err})
                continue

        existing = db.query(FacultyAssignment).filter(
            FacultyAssignment.class_id == cs.id,
            FacultyAssignment.subject_id == sub.id,
            FacultyAssignment.faculty_id == (fac.id if fac else None)
        ).first()

        if existing:
            skipped.append(existing)
            preview_records.append({"row": idx + 1, "class_name": class_name, "subject_code": subject_code, "status": "SKIPPED", "details": "Assignment already exists"})
            continue

        if fac is None:
            skipped_unassigned.append({"class_name": class_name, "subject_code": subject_code})
            preview_records.append({"row": idx + 1, "class_name": class_name, "subject_code": subject_code, "status": "SKIPPED", "details": "Unassigned mapping skipped"})
            continue

        fa = FacultyAssignment(class_id=cs.id, subject_id=sub.id, faculty_id=fac.id)
        if not dry_run:
            db.add(fa)
        created.append(fa)
        preview_records.append({
            "row": idx + 1,
            "class_name": class_name,
            "subject_code": subject_code,
            "faculty_name": fac.full_name,
            "status": "VALID" if dry_run else "CREATED",
            "details": f"Assignment ready: {fac.full_name} -> {subject_code} ({class_name})"
        })

    if errors and not dry_run:
        db.rollback()
        raise ImportValidationError("Faculty assignments import failed validation", errors)

    if not dry_run:
        db.flush()

    return {
        "imported": len(created) if not dry_run else 0,
        "skipped_existing": len(skipped),
        "skipped_unassigned": len(skipped_unassigned),
        "total_records": len(items),
        "valid_count": len(created) if not dry_run else len([r for r in preview_records if r["status"] == "VALID"]),
        "error_count": len(errors),
        "errors": errors,
        "records": preview_records
    }

def import_students(db: Session, items: List[Dict[str, Any]], dry_run: bool = False) -> Dict[str, Any]:
    errors = []
    created = []
    skipped = []
    preview_records = []
    seen_in_batch = set()
    current_student_count = db.query(Student).count()

    existing_students = {s.roll_number: s for s in db.query(Student).all()}
    existing_users = {u.username: u for u in db.query(User).all()}
    existing_emails = {u.email: u.id for u in db.query(User).filter(User.email.isnot(None)).all()}
    class_map = {cs.name: cs.id for cs in db.query(ClassSection).all()}
    pw_cache: Dict[str, str] = {}

    for idx, item in enumerate(items):
        roll_number = item.get("roll_number", "").strip()
        full_name = item.get("full_name", "").strip()
        email = item.get("email", "").strip()
        class_name = item.get("class_name", "").strip()
        semester = item.get("semester", "").strip() or None
        department = item.get("department", "").strip() or None
        password = item.get("password") or _generate_temp_password()

        if not full_name:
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
            email = f"{roll_number}@student.college.edu" 

        if roll_number in seen_in_batch:
            err = f"Row {idx+1}: Duplicate roll_number '{roll_number}' in input batch"
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "identifier": roll_number,
                "login_identifier": roll_number,
                "name": full_name,
                "class_name": class_name or "Unassigned",
                "role": "STUDENT",
                "status": "ERROR",
                "credential_status": "N/A",
                "details": "Duplicate roll number in uploaded batch"
            })
            continue
        seen_in_batch.add(roll_number)

        cs_id = None
        if class_name:
            cs_id = class_map.get(class_name)
            if not cs_id:
                cs = db.query(ClassSection).filter(ClassSection.name == class_name).first()
                if not cs:
                    err = f"Row {idx+1}: Class section '{class_name}' does not exist in database"
                    errors.append(err)
                    preview_records.append({
                        "row": idx + 1,
                        "identifier": roll_number,
                        "login_identifier": roll_number,
                        "name": full_name,
                        "class_name": class_name,
                        "role": "STUDENT",
                        "status": "ERROR",
                        "credential_status": "N/A",
                        "details": f"Referenced class section '{class_name}' not found"
                    })
                    continue
                cs_id = cs.id
                class_map[class_name] = cs_id

        existing_st = existing_students.get(roll_number)
        existing_usr = existing_users.get(roll_number)

        if existing_st or existing_usr:
            if existing_st and existing_usr and existing_st.user_id == existing_usr.id:
                if existing_st.full_name == full_name:
                    skipped.append(existing_st)
                    preview_records.append({
                        "row": idx + 1,
                        "identifier": roll_number,
                        "login_identifier": roll_number,
                        "name": full_name,
                        "class_name": class_name or "Unassigned",
                        "role": "STUDENT",
                        "status": "SKIPPED",
                        "credential_status": "EXISTING_ACCOUNT",
                        "details": f"Identical student account already provisioned (User #{existing_usr.id})"
                    })
                    continue
            err = f"Row {idx+1}: Student roll_number '{roll_number}' already exists with conflicting details"
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "identifier": roll_number,
                "login_identifier": roll_number,
                "name": full_name,
                "class_name": class_name or "Unassigned",
                "role": "STUDENT",
                "status": "ERROR",
                "credential_status": "N/A",
                "details": "Conflict with existing roll number or username"
            })
            continue

        if email and email in existing_emails:
            err = f"Row {idx+1}: User email '{email}' already exists"
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "identifier": roll_number,
                "login_identifier": roll_number,
                "name": full_name,
                "class_name": class_name or "Unassigned",
                "role": "STUDENT",
                "status": "ERROR",
                "credential_status": "N/A",
                "details": "Email already registered to another user"
            })
            continue

        if current_student_count + len(created) + 1 > settings.MAX_STUDENTS:
            err = f"Maximum student capacity of {settings.MAX_STUDENTS} has been reached."
            errors.append(err)
            preview_records.append({
                "row": idx + 1,
                "identifier": roll_number,
                "login_identifier": roll_number,
                "name": full_name,
                "class_name": class_name or "Unassigned",
                "role": "STUDENT",
                "status": "ERROR",
                "credential_status": "N/A",
                "details": err
            })
            break

        assigned_email = email or f"{roll_number.lower()}@student.college.edu"

        if not dry_run:
            if password not in pw_cache:
                pw_cache[password] = get_password_hash(password)
            hashed_pw = pw_cache[password]

            user = User(
                username=roll_number,
                email=assigned_email,
                hashed_password=hashed_pw,
                role=UserRole.STUDENT,
                is_active=True,
                force_password_change=True,
                login_identifier=roll_number
            )
            db.add(user)
            db.flush()

            st = Student(
                user_id=user.id,
                roll_number=roll_number,
                full_name=full_name,
                class_id=cs_id,
                semester=semester,
                department=department,
                is_active=True
            )
            db.add(st)
            created.append(st)

            existing_students[roll_number] = st
            existing_users[roll_number] = user
            existing_emails[assigned_email] = user.id

        preview_records.append({
            "row": idx + 1,
            "identifier": roll_number,
            "login_identifier": roll_number,
            "name": full_name,
            "class_name": class_name or "Unassigned",
            "role": "STUDENT",
            "status": "VALID" if dry_run else "CREATED",
            "credential_status": "TEMPORARY_PASSWORD_ACTIVE",
            "details": f"Student verified (Login ID: {roll_number})" if dry_run else f"Student account provisioned for {full_name} (Login ID: {roll_number})"
        })

    if errors and not dry_run:
        db.rollback()
        raise ImportValidationError("Student import failed validation", errors)

    if not dry_run:
        db.flush()

    return {
        "imported": len(created) if not dry_run else 0,
        "skipped_existing": len(skipped),
        "total_records": len(items),
        "valid_count": len(created) if not dry_run else len([r for r in preview_records if r["status"] == "VALID"]),
        "error_count": len(errors),
        "errors": errors,
        "records": preview_records
    }

def analyze_raw_timetable_fixture(db: Session, fixture: Dict[str, Any]) -> Dict[str, Any]:
    """
    Performs comprehensive structural and reference diagnostics on raw timetable test fixtures
    such as go_on_timetable_import_test.json. Never fabricates missing values or imports unverified data.
    """
    diagnostic_errors = []
    diagnostic_warnings = []

    # 1. Inspect Safety and Verification Flags
    safety = fixture.get("import_safety", {})
    if safety.get("safe_to_use_as_production_data") is False:
        diagnostic_errors.append("Safety Constraint: Fixture is explicitly marked 'safe_to_use_as_production_data: false'. Verification required before live import.")

    # 2. Inspect Institution & Class Metadata
    inst = fixture.get("institution", {})
    inst_name = inst.get("name_as_read") or "Unknown"
    dept_name = inst.get("department_as_read") or "Unknown"
    class_year = inst.get("class_year_as_read") or "Unknown"
    section = inst.get("section")
    semester = inst.get("semester")
    academic_year = inst.get("academic_year")

    missing_inst_fields = []
    if section is None:
        missing_inst_fields.append("section")
    if semester is None:
        missing_inst_fields.append("semester")
    if academic_year is None:
        missing_inst_fields.append("academic_year")

    if missing_inst_fields:
        diagnostic_errors.append(f"Incomplete Class Metadata: Missing required fields: {', '.join(missing_inst_fields)}.")

    # Check department in DB
    existing_dept_classes = db.query(ClassSection).filter(
        or_(
            ClassSection.name.ilike(f"%{dept_name}%"),
            ClassSection.grade_level.ilike(f"%{dept_name}%")
        )
    ).all()
    dept_registered = len(existing_dept_classes) > 0
    if not dept_registered:
        diagnostic_errors.append(f"Unresolved Department: Department '{dept_name}' ({inst_name}) is not registered in the institution database.")

    # 3. Inspect Periods
    periods = fixture.get("periods", [])
    unverified_periods = []
    for p in periods:
        pnum = p.get("period_number")
        start = p.get("start_time")
        end = p.get("end_time")
        if start is None or end is None or p.get("verification_required"):
            unverified_periods.append(pnum)

    if unverified_periods:
        diagnostic_errors.append(f"Unverified Periods: Periods {unverified_periods} have null start/end times and require clock boundary verification.")

    # 4. Inspect Subject Catalogue
    catalogue = fixture.get("subject_catalogue_as_read", [])
    subjects_found = []
    subjects_missing = []
    faculty_found = []
    faculty_missing = []

    for item in catalogue:
        code = item.get("code")
        name = item.get("name_as_read")
        fac_name = item.get("faculty_as_read")

        sub_db = db.query(Subject).filter(Subject.code == code).first() if code else None
        if sub_db:
            subjects_found.append({"code": code, "name": sub_db.name})
        else:
            subjects_missing.append({"code": code, "name_as_read": name})

        if fac_name and fac_name != "All Faculty":
            # Search by partial full_name
            fac_db = db.query(Faculty).filter(Faculty.full_name.ilike(f"%{fac_name.split()[-1]}%")).first()
            if fac_db:
                faculty_found.append({"name": fac_name, "matched_db_faculty": fac_db.full_name, "id": fac_db.id})
            else:
                faculty_missing.append({"name_as_read": fac_name})

    if subjects_missing:
        diagnostic_errors.append(f"Unresolved Subjects: {len(subjects_missing)} subject codes are missing from the system catalog: {', '.join(s['code'] for s in subjects_missing if s.get('code'))}.")

    if faculty_missing:
        diagnostic_errors.append(f"Unresolved Faculty: {len(faculty_missing)} faculty members are not provisioned in the database: {', '.join(f['name_as_read'] for f in faculty_missing)}.")

    # 5. Inspect Weekly Grid Visual Transcription
    weekly_grid = fixture.get("weekly_grid_visual_transcription", {})
    days = weekly_grid.get("days", [])
    incomplete_days = []
    ambiguous_cells = []

    for d in days:
        day_name = d.get("day")
        labels = d.get("visible_labels_left_to_right", [])
        if len(labels) < 7:
            incomplete_days.append({"day": day_name, "visible_cells_count": len(labels), "expected": 7})

        for lbl in labels:
            if "merged" in str(lbl).lower() or "lab" in str(lbl).lower() or "-" in str(lbl) or " " in str(lbl):
                ambiguous_cells.append({"day": day_name, "label": lbl})

    if incomplete_days:
        formatted_days = ", ".join(d["day"] + " (" + str(d["visible_cells_count"]) + "/7 cells)" for d in incomplete_days)
        diagnostic_errors.append(f"Incomplete Day Schedules: Days with missing periods: {formatted_days} due to merged lab cells or unrecorded afternoon hours.")

    if ambiguous_cells:
        diagnostic_warnings.append(f"Ambiguous / Merged Period Cells: {len(ambiguous_cells)} cells contain merged period annotations, multi-period lab identifiers, or combined training codes that must be mapped to discrete period slots 1 through 7.")

    return {
        "is_raw_fixture": True,
        "can_import": False,
        "summary": {
            "total_subject_codes_found": len(subjects_found),
            "total_subject_codes_missing": len(subjects_missing),
            "total_faculty_found": len(faculty_found),
            "total_faculty_missing": len(faculty_missing),
            "unverified_periods_count": len(unverified_periods),
            "incomplete_days_count": len(incomplete_days),
        },
        "institution": {
            "name": inst_name,
            "department": dept_name,
            "registered_in_system": dept_registered,
            "missing_fields": missing_inst_fields
        },
        "unresolved_subjects": subjects_missing,
        "unresolved_faculty": faculty_missing,
        "ambiguous_cells": ambiguous_cells,
        "errors": diagnostic_errors,
        "warnings": diagnostic_warnings,
        "recommendations": [
            "Create or resolve the target class section (e.g. 'II Year Food Technology - Class 1') with academic year and semester.",
            "Define clock boundaries (start_time, end_time) for all daily periods (Periods 1 to 7).",
            "Register all missing subjects in the catalog and assign faculty before importing the schedule.",
            "Expand merged period blocks (e.g. EG, CSL, EEE LAB, PP LAB) to fill discrete period numbers 1 through 7.",
            "Use an adapted schedule fixture (e.g. go_on_timetable_adapted_test.json) with verified codes and assignments."
        ]
    }

def import_timetable(db: Session, items_or_payload: Any, dry_run: bool = False) -> Dict[str, Any]:
    """
    Imports timetable schedules with preview/dry-run support, collision detection,
    and automatic diagnostics for raw timetable test fixtures and hierarchical grid fixtures.
    """
    top_department = ""
    top_academic_year = ""
    top_class_name = ""
    top_periods = []
    fixture_diag = None

    # 1. Handle dictionary payloads (wrapped items, hierarchical grids, or raw fixtures)
    if isinstance(items_or_payload, dict):
        # Detect legacy raw reference fixture
        if (
            items_or_payload.get("fixture_type") == "go-on_timetable_import_test"
            or "weekly_grid_visual_transcription" in items_or_payload
            or "subject_catalogue_as_read" in items_or_payload
        ):
            diag = analyze_raw_timetable_fixture(db, items_or_payload)
            if dry_run:
                return {
                    "success": False,
                    "dry_run": True,
                    "can_import": False,
                    "message": "Raw timetable test fixture validated: contains unverified transcription data and cannot be imported directly into production.",
                    "imported": 0,
                    "skipped_existing": 0,
                    "conflicts": 0,
                    "total_records": 0,
                    "valid_count": 0,
                    "error_count": len(diag["errors"]),
                    "errors": diag["errors"],
                    "warnings": diag["warnings"],
                    "fixture_diagnostics": diag,
                    "categories": {
                        "Safety Constraint": 1,
                        "Incomplete Class Metadata": 1,
                        "Unresolved Department": 1,
                        "Unverified Periods": 1,
                        "Unresolved Subjects": 1,
                        "Unresolved Faculty": 1,
                        "Incomplete Day Schedules": 1
                    }
                }
            else:
                raise ImportValidationError(
                    "Raw timetable test fixture cannot be imported directly as production data without verification",
                    errors=diag["errors"],
                    summary=diag
                )

        # Detect Hierarchical Timetable Grid Format (e.g. go_on_timetable.json)
        if "days" in items_or_payload:
            top_department = str(items_or_payload.get("department") or "").strip()
            top_academic_year = str(items_or_payload.get("academic_year") or "").strip()
            top_class_name = str(items_or_payload.get("class_name") or "").strip()
            top_periods = items_or_payload.get("periods") or []

            flat_items = []
            for d_obj in items_or_payload.get("days", []):
                day_name = str(d_obj.get("day") or "").strip().title()
                for entry in d_obj.get("entries", []):
                    p_list = entry.get("periods")
                    if p_list is None:
                        p_val = entry.get("period") or entry.get("period_number")
                        p_list = [p_val] if p_val is not None else []
                    elif isinstance(p_list, int):
                        p_list = [p_list]

                    sub_code = str(entry.get("subject_code") or "").strip()
                    sub_name = str(entry.get("subject_name") or "").strip()
                    fac_name = str(entry.get("faculty_name") or "").strip()
                    is_merged = len(p_list) > 1
                    verification_req = bool(entry.get("verification_required"))

                    for p_num in p_list:
                        flat_items.append({
                            "class_name": top_class_name,
                            "department": top_department,
                            "academic_year": top_academic_year,
                            "day_of_week": day_name,
                            "period_number": p_num,
                            "subject_code": sub_code,
                            "subject_name": sub_name,
                            "faculty_name": fac_name,
                            "span_periods": p_list if is_merged else None,
                            "is_merged_lab": is_merged,
                            "verification_required": verification_req
                        })
            items = flat_items
            if "dry_run" in items_or_payload:
                dry_run = bool(items_or_payload["dry_run"])
        elif "items" in items_or_payload:
            items = items_or_payload["items"]
            if "dry_run" in items_or_payload:
                dry_run = bool(items_or_payload["dry_run"])
        elif "entries" in items_or_payload:
            items = items_or_payload["entries"]
        else:
            items = [items_or_payload]
    elif isinstance(items_or_payload, list):
        items = items_or_payload
    else:
        raise ImportValidationError("Invalid timetable import payload format. Expected list or object with 'items' or 'days'.")

    SUBJECT_ALIASES = {
        "CET-C": ["CET (C.M)", "CET (CM)", "CET", "U23CET101", "Career Enhancement Training"],
        "CET-M": ["CET (C.M)", "CET (CM)", "CET", "U23CET101", "Career Enhancement Training"],
        "CET (C.M)": ["CET (CM)", "CET-C", "CET-M", "CET", "Career Enhancement Training"],
        "CET (CM)": ["CET (C.M)", "CET-C", "CET-M", "CET", "Career Enhancement Training"],
        "EPL": ["U23GE111", "Engineering Practices Lab"],
        "PP-LAB6": ["PP", "U23CS205", "Python Programming", "Python Programming Lab"],
        "PP-LAB2": ["PP", "U23CS205", "Python Programming", "Python Programming Lab"],
        "PP LAB": ["PP", "U23CS205", "Python Programming", "Python Programming Lab"],
        "EEE LAB": ["EEE", "U23EN102", "Effective English for Engineers"],
    }

    errors = []
    warnings = []
    created = []
    skipped = []
    conflicts = []
    preview_records = []
    seen_slots_in_batch = set()

    for idx, item in enumerate(items):
        class_name = str(item.get("class_name") or "").strip()
        department = str(item.get("department") or top_department).strip()
        academic_year = str(item.get("academic_year") or top_academic_year).strip()
        day_of_week = str(item.get("day_of_week") or "").strip().title()
        period_number = item.get("period_number")
        subject_code = str(item.get("subject_code") or "").strip()
        subject_name = str(item.get("subject_name") or "").strip()
        faculty_name = str(item.get("faculty_name") or "").strip()
        faculty_emp_id = item.get("faculty_employee_id") or item.get("faculty_username")
        span_periods = item.get("span_periods")
        is_merged_lab = bool(item.get("is_merged_lab"))

        row_num = idx + 1
        slot_desc = f"{day_of_week} Period {period_number}"
        if span_periods and len(span_periods) > 1:
            slot_desc = f"{slot_desc} [Merged Block: P{min(span_periods)}-P{max(span_periods)}]"

        slot_key = (class_name, day_of_week, period_number)

        if not class_name or not day_of_week or period_number is None or not subject_code:
            missing_f = []
            if not class_name: missing_f.append("class_name")
            if not day_of_week: missing_f.append("day_of_week")
            if period_number is None: missing_f.append("period_number")
            if not subject_code: missing_f.append("subject_code")
            reason = f"Missing required slot fields: {', '.join(missing_f)}"
            action = "Provide valid class_name, day_of_week, period_number, and subject_code for each slot."
            err = f"Row {row_num}: {reason}"
            errors.append(err)
            preview_records.append({
                "row": row_num,
                "class_name": class_name or "—",
                "day_of_week": day_of_week or "—",
                "period_number": period_number or "—",
                "subject_code": subject_code or "—",
                "status": "ERROR",
                "blocking": True,
                "category": "Missing Required Metadata",
                "field": ", ".join(missing_f),
                "submitted_value": str(item),
                "reason": reason,
                "action_needed": action,
                "details": f"{reason}. {action}"
            })
            continue

        if slot_key in seen_slots_in_batch:
            reason = f"Duplicate slot ({day_of_week} Period {period_number} for '{class_name}') defined multiple times in upload"
            action = "Ensure each timetable slot has a single subject assignment."
            err = f"Row {row_num}: {reason}"
            errors.append(err)
            preview_records.append({
                "row": row_num,
                "class_name": class_name,
                "day_of_week": day_of_week,
                "period_number": period_number,
                "subject_code": subject_code,
                "status": "ERROR",
                "blocking": True,
                "category": "Schedule Conflicts",
                "field": "period_number",
                "submitted_value": slot_desc,
                "reason": reason,
                "action_needed": action,
                "details": f"{reason}. {action}"
            })
            continue
        seen_slots_in_batch.add(slot_key)

        # 1. Resolve ClassSection
        cs = None
        if class_name:
            cs = db.query(ClassSection).filter(ClassSection.name == class_name).first()

        if not cs and (department or academic_year) and class_name:
            candidates = [
                f"{academic_year} {department} - {class_name}".strip(),
                f"{department} - {class_name}".strip(),
                f"{academic_year} {class_name}".strip()
            ]
            for cand in candidates:
                cs = db.query(ClassSection).filter(ClassSection.name == cand).first()
                if cs:
                    break

        if not cs and department and class_name:
            cs = db.query(ClassSection).filter(
                ClassSection.name.ilike(f"%{department}%"),
                ClassSection.name.ilike(f"%{class_name}%")
            ).first()

        if not cs:
            target_class_display = f"{academic_year} {department} - {class_name}".strip() if department else class_name
            reason = f"Class section '{target_class_display}' not found in database"
            action = f"Administrator must register class section '{target_class_display}' in Super Admin -> Classes & Subjects before importing timetable."
            err = f"Row {row_num}: {reason}"
            errors.append(err)
            preview_records.append({
                "row": row_num,
                "class_name": class_name,
                "department": department,
                "academic_year": academic_year,
                "day_of_week": day_of_week,
                "period_number": period_number,
                "subject_code": subject_code,
                "status": "ERROR",
                "blocking": True,
                "category": "Unknown Department or Class",
                "field": "class_name / department",
                "submitted_value": f"class='{class_name}', dept='{department}', year='{academic_year}'",
                "reason": reason,
                "action_needed": action,
                "details": f"{reason}. {action}"
            })
            continue

        # 2. Resolve Period
        p = db.query(Period).filter(Period.period_number == period_number).first()
        if not p:
            reason = f"Period number {period_number} is not defined in the institutional bell schedule"
            action = f"Configure Period {period_number} with valid start and end times in Periods & Timetable settings."
            err = f"Row {row_num}: {reason}"
            errors.append(err)
            preview_records.append({
                "row": row_num,
                "class_name": cs.name,
                "day_of_week": day_of_week,
                "period_number": period_number,
                "subject_code": subject_code,
                "status": "ERROR",
                "blocking": True,
                "category": "Invalid or Missing Period Times",
                "field": "period_number",
                "submitted_value": str(period_number),
                "reason": reason,
                "action_needed": action,
                "details": f"{reason}. {action}"
            })
            continue

        # 3. Resolve Subject & Aliases
        sub = db.query(Subject).filter(Subject.code == subject_code).first()
        if not sub:
            sub = db.query(Subject).filter(func.lower(Subject.code) == subject_code.lower()).first()
        if not sub:
            sub = db.query(Subject).filter(Subject.name.ilike(subject_code)).first()
        if not sub:
            aliases = SUBJECT_ALIASES.get(subject_code, [])
            for alias in aliases:
                sub = db.query(Subject).filter(or_(Subject.code == alias, Subject.name.ilike(alias))).first()
                if sub:
                    break

        if not sub:
            sub_name_suffix = f" ({subject_name})" if subject_name else ""
            reason = f"Subject code '{subject_code}'{sub_name_suffix} is not registered in catalog"
            action = f"Import or create subject '{subject_code}' in Subjects catalog before importing schedule."
            err = f"Row {row_num}: {reason}"
            errors.append(err)
            preview_records.append({
                "row": row_num,
                "class_name": cs.name,
                "day_of_week": day_of_week,
                "period_number": period_number,
                "subject_code": subject_code,
                "status": "ERROR",
                "blocking": True,
                "category": "Unknown Subject Code",
                "field": "subject_code",
                "submitted_value": subject_code,
                "reason": reason,
                "action_needed": action,
                "details": f"{reason}. {action}"
            })
            continue

        # 4. Resolve Faculty Assignment & Multi-Instructor Labs
        fa = db.query(FacultyAssignment).filter(
            FacultyAssignment.class_id == cs.id,
            FacultyAssignment.subject_id == sub.id
        ).first()

        resolved_faculties = []
        if faculty_emp_id:
            rf = db.query(Faculty).filter(
                or_(
                    Faculty.employee_id == faculty_emp_id,
                    Faculty.user_id.in_(db.query(User.id).filter(User.username == faculty_emp_id))
                )
            ).first()
            if rf:
                resolved_faculties.append(rf)
        elif faculty_name:
            instructor_names = [n.strip() for n in re.split(r"[/,]|(?:\band\b)", faculty_name) if n.strip()]
            for iname in instructor_names:
                rf = db.query(Faculty).filter(
                    or_(
                        Faculty.employee_id == iname,
                        Faculty.full_name.ilike(f"%{iname.split()[-1]}%"),
                        Faculty.full_name.ilike(f"%{iname}%")
                    )
                ).first()
                if rf and rf not in resolved_faculties:
                    resolved_faculties.append(rf)

        if not fa:
            if resolved_faculties:
                if not dry_run:
                    fa = FacultyAssignment(class_id=cs.id, subject_id=sub.id, faculty_id=resolved_faculties[0].id)
                    db.add(fa)
                    db.flush()
                    for add_fac in resolved_faculties[1:]:
                        fa.authorized_faculty.append(add_fac)
                assignment_note = f"Auto-linked to {', '.join(f.full_name for f in resolved_faculties)}"
            else:
                if not dry_run:
                    fa = FacultyAssignment(class_id=cs.id, subject_id=sub.id, faculty_id=None)
                    db.add(fa)
                    db.flush()
                assignment_note = "Pending faculty assignment"
                warnings.append(f"Row {row_num}: Slot has pending faculty assignment for '{sub.code}'.")
        else:
            assignment_note = fa.display_faculty_name

        # 5. Collision Check: Check if slot already occupied
        existing_slot = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                FacultyAssignment.class_id == cs.id,
                TimetableEntry.day_of_week == day_of_week,
                TimetableEntry.period_id == p.id
            )
            .first()
        )

        if existing_slot:
            existing_sub = existing_slot.assignment.subject if existing_slot.assignment else None
            if existing_sub and existing_sub.id == sub.id:
                skipped.append(existing_slot)
                preview_records.append({
                    "row": row_num,
                    "class_name": cs.name,
                    "day_of_week": day_of_week,
                    "period_number": period_number,
                    "subject_code": sub.code,
                    "faculty": assignment_note,
                    "status": "SKIPPED",
                    "blocking": False,
                    "category": "Existing Records",
                    "field": "slot",
                    "submitted_value": slot_desc,
                    "reason": "Identical slot already exists in schedule",
                    "action_needed": "None (record safely skipped).",
                    "details": "Identical slot already exists in schedule"
                })
                continue
            else:
                existing_code = existing_sub.code if existing_sub else "Unknown"
                reason = f"Slot collision on {day_of_week} Period {period_number} for '{cs.name}'. Already occupied by '{existing_code}'"
                action = f"Modify conflicting timetable entry or change period slot."
                err = f"Row {row_num}: {reason}"
                errors.append(err)
                conflicts.append(row_num)
                preview_records.append({
                    "row": row_num,
                    "class_name": cs.name,
                    "day_of_week": day_of_week,
                    "period_number": period_number,
                    "subject_code": sub.code,
                    "status": "CONFLICT",
                    "blocking": True,
                    "category": "Schedule Conflicts",
                    "field": "slot",
                    "submitted_value": slot_desc,
                    "reason": reason,
                    "action_needed": action,
                    "details": f"Conflict: Slot already occupied by '{existing_code}'"
                })
                continue

        if not dry_run and fa:
            tt = TimetableEntry(
                assignment_id=fa.id,
                period_id=p.id,
                day_of_week=day_of_week
            )
            db.add(tt)
            created.append(tt)

        preview_records.append({
            "row": row_num,
            "class_name": cs.name,
            "day_of_week": day_of_week,
            "period_number": period_number,
            "period_time": f"{p.start_time}-{p.end_time}",
            "subject_code": sub.code,
            "faculty": assignment_note,
            "status": "VALID" if dry_run else "CREATED",
            "blocking": False,
            "category": "Valid Records",
            "field": "—",
            "submitted_value": slot_desc,
            "reason": "—",
            "action_needed": "—",
            "details": f"Slot verified ({assignment_note})" if dry_run else f"Slot scheduled successfully ({assignment_note})"
        })

    if errors and not dry_run:
        db.rollback()
        raise ImportValidationError("Timetable import failed validation", errors)

    if not dry_run:
        db.flush()

    categories = {}
    for r in preview_records:
        if r.get("blocking") or r.get("status") in ("ERROR", "CONFLICT", "VERIFICATION_REQUIRED"):
            cat = r.get("category", "General Errors")
            categories[cat] = categories.get(cat, 0) + 1

    valid_count = len(created) if not dry_run else len([r for r in preview_records if r.get("status") == "VALID"])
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
    }

def import_college_seed_bundle(db: Session, seed_dir: str = "college_seed") -> Dict[str, Any]:
    base_path = os.path.abspath(seed_dir)
    results = {}

    # 1. Class Sections
    cs_path = os.path.join(base_path, "class_sections.json")
    if os.path.exists(cs_path):
        with open(cs_path, "r", encoding="utf-8") as f:
            items = json.load(f)
            res = import_class_sections(db, items)
            results["class_sections"] = {"imported": res["imported"], "skipped_existing": res["skipped_existing"]}

    # 2. Periods
    p_path = os.path.join(base_path, "periods.json")
    if os.path.exists(p_path):
        with open(p_path, "r", encoding="utf-8") as f:
            items = json.load(f)
            res = import_periods(db, items)
            results["periods"] = {"imported": res["imported"], "skipped_existing": res["skipped_existing"]}

    # 3. Subjects
    sub_path = os.path.join(base_path, "subjects.json")
    if os.path.exists(sub_path):
        with open(sub_path, "r", encoding="utf-8") as f:
            items = json.load(f)
            res = import_subjects(db, items)
            results["subjects"] = {"imported": res["imported"], "skipped_existing": res["skipped_existing"]}

    # 4. Faculty (optional)
    fac_path = os.path.join(base_path, "faculty.json")
    if os.path.exists(fac_path):
        with open(fac_path, "r", encoding="utf-8") as f:
            items = json.load(f)
            res = import_faculty(db, items)
            results["faculty"] = {"imported": res["imported"], "skipped_existing": res["skipped_existing"]}

    # 5. Faculty Assignments
    fa_path = os.path.join(base_path, "faculty_assignments.json")
    if os.path.exists(fa_path):
        with open(fa_path, "r", encoding="utf-8") as f:
            items = json.load(f)
            res = import_faculty_assignments(db, items)
            results["faculty_assignments"] = {
                "imported": res["imported"],
                "skipped_existing": res["skipped_existing"],
                "skipped_unassigned": res.get("skipped_unassigned", 0)
            }

    # 6. Class 1 Timetable
    tt_path = os.path.join(base_path, "timetable_class1.json")
    if os.path.exists(tt_path):
        with open(tt_path, "r", encoding="utf-8") as f:
            items = json.load(f)
            res = import_timetable(db, items)
            results["timetable_entries"] = {
                "imported": res["imported"],
                "skipped_existing": res["skipped_existing"],
                "skipped_unassigned": res.get("skipped_unassigned", 0)
            }

    db.commit()
    return results



def seed_temporary_dev_timetable(db: Session, class_name: Optional[str] = None, force_reset: bool = True) -> Dict[str, Any]:
    """
    Seeds the TEMPORARY DEVELOPMENT TIMETABLE for Class 1 and/or Class 2.
    This dataset is strictly for development and local testing.
    Ensures temporary faculty (FAC01-FAC05), subjects, periods, assignments, and 42 period slots per class (Mon-Sat P1-P7).
    """
    from app.models.attendance import ClassSession

    # 1. Ensure Periods (1..7)
    periods_data = [
        (1, "Period 1", "09:10", "10:00"),
        (2, "Period 2", "10:00", "10:50"),
        (3, "Period 3", "11:10", "12:00"),
        (4, "Period 4", "12:00", "12:50"),
        (5, "Period 5", "13:40", "14:30"),
        (6, "Period 6", "14:30", "15:20"),
        (7, "Period 7", "15:20", "16:10"),
    ]
    periods_map = {}
    for pnum, pname, pstart, pend in periods_data:
        p = db.query(Period).filter(Period.period_number == pnum).first()
        if not p:
            p = Period(period_number=pnum, name=pname, start_time=pstart, end_time=pend)
            db.add(p)
            db.flush()
        elif pnum == 6:
            p.start_time = pstart
            p.end_time = pend
            db.flush()
        periods_map[pnum] = p

    # 2. Ensure Class Sections
    cs1_name = "II Year CSE Cyber Security - Class 1"
    cs2_name = "III Year CSE Cyber Security - Class 2"

    cs1 = db.query(ClassSection).filter(ClassSection.name == cs1_name).first()
    if not cs1:
        cs1 = ClassSection(name=cs1_name, grade_level="II Year", academic_year="2026-2027")
        db.add(cs1)
        db.flush()

    cs2 = db.query(ClassSection).filter(ClassSection.name == cs2_name).first()
    if not cs2:
        cs2 = ClassSection(name=cs2_name, grade_level="III Year", academic_year="2026-2027")
        db.add(cs2)
        db.flush()

    # 3. Ensure Subjects (Combined Class 1 + Class 2)
    subjects_data = [
        ("FDS", "Foundations of Data Science"),
        ("DMC", "Discrete Mathematics for Computing"),
        ("FDS LAB", "Foundations of Data Science Laboratory"),
        ("DPCO", "Digital Principles & Computer Organization"),
        ("OOPS", "Object Oriented Programming Systems"),
        ("DS", "Data Structures"),
        ("ACE-I", "Aptitude & Communication Enhancement I"),
        ("UHV", "Universal Human Values"),
        ("IKS", "Indian Knowledge System"),
        ("DS LAB", "Data Structures Laboratory"),
        ("IIC", "Innovation & Incubation Cell"),
        ("JAVA LAB", "Java Programming Laboratory"),
        ("TWM", "Tutor Ward Meeting"),
        ("LIB", "Library Hour"),
        ("ASSOC", "Department Association Hour"),
        ("AIML", "Artificial Intelligence & Machine Learning"),
        ("LP", "Linux Programming"),
        ("SDBMS", "Secure Database Management Systems"),
        ("ESSS", "Engineering Secure Software Systems"),
        ("SDBMS LAB", "Secure Database Management Systems Lab"),
        ("CC", "Cloud Computing"),
        ("E&I", "Entrepreneurship and Innovation"),
        ("CC-I", "Campus to Corporate-I"),
        ("LINUX LAB", "Linux Laboratory"),
        ("ESSS LAB", "Engineering Secure Software Systems Laboratory"),
        ("CF", "Cyber Forensics"),
        ("CF LAB", "Cyber Forensics Laboratory"),
    ]
    subjects_map = {}
    for code, name in subjects_data:
        s = db.query(Subject).filter(Subject.code == code).first()
        if not s:
            s = Subject(code=code, name=name)
            db.add(s)
            db.flush()
        else:
            if s.name != name:
                s.name = name
                db.flush()
        subjects_map[code] = s

    # Ensure any already created subjects in DB (e.g. IKS) are included in subjects_map
    for s in db.query(Subject).all():
        if s.code not in subjects_map:
            subjects_map[s.code] = s

    # 4. Ensure Temporary Faculty
    dev_faculty_data = [
        ("FAC01", "Mathu Metlda", "fac01", "fac01@college.edu"),
        ("FAC02", "Showmiya", "fac02", "fac02@college.edu"),
        ("FAC03", "Sivakumar", "fac03", "fac03@college.edu"),
        ("FAC04", "Shankar", "fac04", "fac04@college.edu"),
        ("FAC05", "Santhiya", "fac05", "fac05@college.edu"),
        ("FAC06", "Lakshmi Narayanan", "fac06", "fac06@college.edu"),
        ("FAC07", "Princy", "fac07", "fac07@college.edu"),
        ("FAC08", "Gowri Manohari", "fac08", "fac08@college.edu"),
    ]
    faculty_map = {}
    for emp_id, full_name, username, email in dev_faculty_data:
        fac = db.query(Faculty).filter(Faculty.employee_id == emp_id).first()
        if not fac:
            user = db.query(User).filter(User.username == username).first()
            if not user:
                user = User(
                    username=username,
                    email=email,
                    hashed_password=get_password_hash("faculty123"),
                    role=UserRole.FACULTY,
                    is_active=True,
                    login_identifier=emp_id
                )
                db.add(user)
                db.flush()
            fac = Faculty(
                user_id=user.id,
                employee_id=emp_id,
                full_name=full_name,
                department="CSE Cyber Security"
            )
            db.add(fac)
            db.flush()
        faculty_map[emp_id] = fac

    # Determine which classes to seed
    classes_to_seed = []
    if class_name == "all":
        classes_to_seed = [(cs1, "Class 1"), (cs2, "Class 2")]
    elif class_name:
        if "Class 2" in class_name or class_name == cs2_name:
            classes_to_seed.append((cs2, "Class 2"))
        elif "Class 1" in class_name or class_name == cs1_name:
            classes_to_seed.append((cs1, "Class 1"))
        else:
            found_cs = db.query(ClassSection).filter(ClassSection.name == class_name).first()
            if found_cs and (found_cs.id == cs2.id or found_cs.name == cs2_name):
                classes_to_seed.append((cs2, "Class 2"))
            elif found_cs:
                classes_to_seed.append((found_cs, found_cs.name))
            else:
                classes_to_seed.append((cs1, "Class 1"))
    else:
        # Default: Class 1 (preserves exact backward compatibility for existing Class 1 workflows)
        classes_to_seed = [(cs1, "Class 1")]


    # 5. Class 1 Assignments & Schedule Specification
    class1_assignments_spec = {
        "DMC": "FAC07",
        "DS": "FAC02",
        "OOPS": "FAC03",
        "DPCO": "FAC06",
        "FDS": "FAC05",
        "DS LAB": "FAC02",
        "JAVA LAB": "FAC03",
        "ACE-I": "FAC08",
        "UHV": "FAC05",
        "LIB": "FAC05",
        "IIC": "FAC05",
        "TWM": "FAC01",
        "ASSOC": "FAC05",
        "FDS LAB": None,
    }

    has_iks = "IKS" in subjects_map
    if has_iks:
        class1_assignments_spec["IKS"] = "FAC05"

    class1_authorized_faculty_spec = {
        "ACE-I": ["FAC08", "FAC04"],
        "TWM": ["FAC01", "FAC02", "FAC04", "FAC03", "FAC05"],
        "ASSOC": ["FAC05"],
        "DPCO": ["FAC06"],
        "DMC": ["FAC07"],
    }

    class1_schedule = [
        # Monday
        ("Monday", 1, "FDS"),
        ("Monday", 2, "DMC"),
        ("Monday", 3, "FDS LAB"),
        ("Monday", 4, "FDS LAB"),
        ("Monday", 5, "DPCO"),
        ("Monday", 6, "OOPS"),
        ("Monday", 7, "DS"),
        # Tuesday
        ("Tuesday", 1, "DMC"),
        ("Tuesday", 2, "FDS"),
        ("Tuesday", 3, "DPCO"),
        ("Tuesday", 4, "DMC"),
        ("Tuesday", 5, "OOPS"),
        ("Tuesday", 6, "LIB"),
        ("Tuesday", 7, "DPCO"),
        # Wednesday
        ("Wednesday", 1, "OOPS"),
        ("Wednesday", 2, "DMC"),
        ("Wednesday", 3, "DPCO"),
        ("Wednesday", 4, "DS"),
        ("Wednesday", 5, "ACE-I"),
        ("Wednesday", 6, "ACE-I"),
        ("Wednesday", 7, "ACE-I"),
        # Thursday
        ("Thursday", 1, "DPCO"),
        ("Thursday", 2, "IKS" if has_iks else "UHV"),
        ("Thursday", 3, "DS LAB"),
        ("Thursday", 4, "DS LAB"),
        ("Thursday", 5, "IIC"),
        ("Thursday", 6, "DS"),
        ("Thursday", 7, "FDS"),
        # Friday
        ("Friday", 1, "DS"),
        ("Friday", 2, "FDS"),
        ("Friday", 3, "JAVA LAB"),
        ("Friday", 4, "JAVA LAB"),
        ("Friday", 5, "TWM"),
        ("Friday", 6, "DMC"),
        ("Friday", 7, "OOPS"),
        # Saturday
        ("Saturday", 1, "IKS" if has_iks else "UHV"),
        ("Saturday", 2, "OOPS"),
        ("Saturday", 3, "DMC"),
        ("Saturday", 4, "DS"),
        ("Saturday", 5, "ASSOC"),
        ("Saturday", 6, "ASSOC"),
        ("Saturday", 7, "ASSOC"),
    ]

    # 6. Class 2 Assignments & Schedule Specification
    class2_assignments_spec = {
        "CF": "FAC05",       # Mrs. R. Sandhiya (POP) mapped explicitly to dev faculty FAC05
        "SDBMS": "FAC04",    # Mr. D. Shankar
        "CC": "FAC01",       # Dr. T. Mathu
        "LP": "FAC03",       # Dr. K. Sivakumar
        "AIML": "FAC04",     # Mr. D. Shankar
        "ESSS": "FAC02",     # Mrs. P. Showmiya
        "SDBMS LAB": "FAC04",# Mr. D. Shankar
        "CC-I": "FAC03",     # Dr. K. Sivakumar
        "E&I": "FAC02",      # Mrs. P. Showmiya
        "LIB": "FAC02",      # Mrs. P. Showmiya
        "TWM": None,         # All Faculty Members (Pending)
        "IIC": "FAC02",      # Mrs. P. Showmiya
        "LINUX LAB": None,   # Unassigned (Pending)
        "CF LAB": None,      # Unassigned (Pending)
        "ESSS LAB": None,    # Unassigned (Pending)
    }

    class2_schedule = [
        # Monday
        ("Monday", 1, "AIML"),
        ("Monday", 2, "LP"),
        ("Monday", 3, "SDBMS"),
        ("Monday", 4, "LP"),
        ("Monday", 5, "ESSS"),
        ("Monday", 6, "SDBMS LAB"),
        ("Monday", 7, "SDBMS LAB"),
        # Tuesday
        ("Tuesday", 1, "ESSS"),
        ("Tuesday", 2, "AIML"),
        ("Tuesday", 3, "CC"),
        ("Tuesday", 4, "ESSS"),
        ("Tuesday", 5, "SDBMS"),
        ("Tuesday", 6, "LP"),
        ("Tuesday", 7, "E&I"),
        # Wednesday
        ("Wednesday", 1, "SDBMS"),
        ("Wednesday", 2, "ESSS"),
        ("Wednesday", 3, "CC-I"),
        ("Wednesday", 4, "CC-I"),
        ("Wednesday", 5, "CC-I"),
        ("Wednesday", 6, "LIB"),
        ("Wednesday", 7, "CC"),
        # Thursday
        ("Thursday", 1, "CC"),
        ("Thursday", 2, "AIML"),
        ("Thursday", 3, "E&I"),
        ("Thursday", 4, "SDBMS"),
        ("Thursday", 5, "IIC"),
        ("Thursday", 6, "LINUX LAB"),
        ("Thursday", 7, "LINUX LAB"),
        # Friday
        ("Friday", 1, "LP"),
        ("Friday", 2, "SDBMS"),
        ("Friday", 3, "CC"),
        ("Friday", 4, "ESSS"),
        ("Friday", 5, "TWM"),
        ("Friday", 6, "ESSS LAB"),
        ("Friday", 7, "ESSS LAB"),
        # Saturday
        ("Saturday", 1, "CF"),
        ("Saturday", 2, "AIML"),
        ("Saturday", 3, "CF LAB"),
        ("Saturday", 4, "CF LAB"),
        ("Saturday", 5, "CF"),
        ("Saturday", 6, "CF"),
        ("Saturday", 7, "CF"),
    ]

    total_created = 0
    total_skipped = 0
    seeded_class_names = []

    for target_cs, label in classes_to_seed:
        is_class2 = (target_cs.id == cs2.id or target_cs.name == cs2_name)
        spec = class2_assignments_spec if is_class2 else class1_assignments_spec
        sched = class2_schedule if is_class2 else class1_schedule

        # Ensure faculty assignments
        assignments_map = {}
        for sub_code, fac_emp in spec.items():
            sub = subjects_map[sub_code]
            fac_id = faculty_map[fac_emp].id if fac_emp else None
            fa = db.query(FacultyAssignment).filter(
                FacultyAssignment.class_id == target_cs.id,
                FacultyAssignment.subject_id == sub.id,
            ).first()
            if not fa:
                fa = FacultyAssignment(
                    class_id=target_cs.id,
                    subject_id=sub.id,
                    faculty_id=fac_id
                )
                db.add(fa)
                db.flush()
            else:
                fa.faculty_id = fac_id

            if not is_class2 and sub_code in class1_authorized_faculty_spec:
                auth_emps = class1_authorized_faculty_spec[sub_code]
                fa.authorized_faculty = [faculty_map[emp] for emp in auth_emps if emp in faculty_map]

            assignments_map[sub_code] = fa

        # If force_reset, remove existing TimetableEntry for this class if not linked to ClassSession
        if force_reset:
            existing_entries = (
                db.query(TimetableEntry)
                .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                .filter(FacultyAssignment.class_id == target_cs.id)
                .all()
            )
            for ent in existing_entries:
                has_sess = db.query(ClassSession).filter(ClassSession.timetable_entry_id == ent.id).first()
                if not has_sess:
                    db.delete(ent)
            db.flush()

        for day, pnum, sub_code in sched:
            p = periods_map[pnum]
            fa = assignments_map[sub_code]

            existing = db.query(TimetableEntry).filter(
                TimetableEntry.day_of_week == day,
                TimetableEntry.period_id == p.id,
                TimetableEntry.assignment_id == fa.id
            ).first()

            if existing:
                total_skipped += 1
            else:
                tt = TimetableEntry(
                    day_of_week=day,
                    period_id=p.id,
                    assignment_id=fa.id
                )
                db.add(tt)
                total_created += 1

        seeded_class_names.append(target_cs.name)

    db.commit()
    return {
        "status": "success",
        "message": f"Temporary development timetable initialized for {', '.join(seeded_class_names)}",
        "created_slots": total_created,
        "skipped_existing": total_skipped,
        "total_slots": len(classes_to_seed) * 42,
        "classes": seeded_class_names,
        "is_temporary_dev": True
    }

