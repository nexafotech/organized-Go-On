with open("app/api/student.py", "r", encoding="utf-8") as f:
    c = f.read()

import_target = "from app.models.academic import TimetableEntry, FacultyAssignment, Period, Subject"
import_replacement = """from app.models.academic import TimetableEntry, FacultyAssignment, Period, Subject
from app.models.hod import FacultySubstitution, SubstitutionStatus
from app.engines.timetable_engine import get_ist_now, normalize_day_name"""

assert import_target in c, "import_target not found in app/api/student.py"
c = c.replace(import_target, import_replacement, 1)

target_tt = """    timetable = []
    for e in entries:
        assign = e.assignment
        period = e.period
        fac_name = assign.faculty.full_name if (assign and assign.faculty) else "Faculty assignment pending"
        timetable.append({
            "day_of_week": e.day_of_week,
            "period_number": period.period_number if period else None,
            "period_name": period.name if period else None,
            "start_time": period.start_time if period else None,
            "end_time": period.end_time if period else None,
            "subject_code": assign.subject.code if assign and assign.subject else None,
            "subject_name": assign.subject.name if assign and assign.subject else None,
            "faculty_name": fac_name,
            "room": e.room,
        })"""

replacement_tt = """    # Fetch confirmed substitutions for this class
    now_ist = get_ist_now()
    today_str = now_ist.strftime("%Y-%m-%d")
    today_weekday = now_ist.strftime("%A")

    active_subs = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.class_id == student.class_id,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
        )
        .all()
    )

    timetable = []
    for e in entries:
        assign = e.assignment
        period = e.period
        orig_fac_name = assign.faculty.full_name if (assign and assign.faculty) else "Faculty assignment pending"
        display_fac_name = orig_fac_name
        is_sub = False
        sub_fac_name = None

        # Check if this slot has a confirmed substitution
        # Matches by timetable_entry_id or (date == today_str and period_id matches)
        matching_sub = next((
            s for s in active_subs
            if (s.timetable_entry_id == e.id) or
            (s.period_id == e.period_id and s.date == today_str and normalize_day_name(e.day_of_week) == normalize_day_name(today_weekday))
        ), None)

        if matching_sub and matching_sub.substitute_faculty:
            is_sub = True
            sub_fac_name = matching_sub.substitute_faculty.full_name
            display_fac_name = f"{sub_fac_name} (Substitute)"

        timetable.append({
            "day_of_week": e.day_of_week,
            "period_number": period.period_number if period else None,
            "period_name": period.name if period else None,
            "start_time": period.start_time if period else None,
            "end_time": period.end_time if period else None,
            "subject_code": assign.subject.code if assign and assign.subject else None,
            "subject_name": assign.subject.name if assign and assign.subject else None,
            "faculty_name": display_fac_name,
            "room": e.room,
            "is_substituted": is_sub,
            "original_faculty_name": orig_fac_name if is_sub else None,
            "substitute_faculty_name": sub_fac_name if is_sub else None,
            "substitution_status": matching_sub.status.value if (matching_sub and hasattr(matching_sub.status, "value")) else None,
        })"""

assert target_tt in c, "target_tt not found in app/api/student.py"
c = c.replace(target_tt, replacement_tt, 1)

with open("app/api/student.py", "w", encoding="utf-8") as f:
    f.write(c)

print("Successfully updated app/api/student.py with substitution-aware timetable!")
