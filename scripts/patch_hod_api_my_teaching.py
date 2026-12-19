with open('app/api/hod.py', 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Define _get_hod_my_teaching_data
helper_code = '''
def _get_hod_my_teaching_data(db: Session, current_user: User, dept: str) -> Dict[str, Any]:
    from app.engines.timetable_engine import (
        get_faculty_schedule, get_active_and_upcoming_class, get_ist_now, normalize_day_name
    )
    from app.models.academic import FacultyAssignment, assignment_authorized_faculty
    from app.models.attendance import ClassSession, SessionStatus
    from sqlalchemy import or_

    fac = current_user.faculty_profile
    if not fac:
        return {
            "has_teaching_assignments": False,
            "faculty_id": None,
            "faculty_name": current_user.username,
            "department": dept,
            "today_classes": [],
            "current_class": None,
            "upcoming_class": None,
            "all_teaching_assignments": [],
            "weekly_timetable": [],
            "summary": {
                "total_assigned_classes": 0,
                "today_classes_count": 0,
                "completed_today": 0,
                "in_progress_today": 0,
                "not_started_today": 0,
            }
        }

    now_ist = get_ist_now()
    today_str = now_ist.strftime("%Y-%m-%d")
    today_weekday = now_ist.strftime("%A")
    current_time_str = now_ist.strftime("%H:%M")

    # 1. Unique assignments for this HOD/Faculty
    assignments = (
        db.query(FacultyAssignment)
        .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)
        .filter(
            or_(
                FacultyAssignment.faculty_id == fac.id,
                assignment_authorized_faculty.c.faculty_id == fac.id
            )
        )
        .distinct()
        .all()
    )

    all_assignments_list = []
    for a in assignments:
        all_assignments_list.append({
            "assignment_id": a.id,
            "subject_id": a.subject_id,
            "subject_name": a.subject.name if a.subject else "—",
            "subject_code": a.subject.code if a.subject else "—",
            "class_id": a.class_id,
            "class_name": a.class_section.name if a.class_section else "—",
            "academic_year": a.class_section.academic_year if a.class_section else "—",
            "department": dept,
        })

    has_assignments = len(all_assignments_list) > 0

    # 2. Weekly timetable for this HOD
    weekly_tt = get_faculty_schedule(db, fac.id)

    # 3. Today's classes
    today_classes = []
    completed_today = 0
    in_progress_today = 0
    not_started_today = 0

    for item in weekly_tt:
        if normalize_day_name(item.get("day_of_week") or "") == normalize_day_name(today_weekday):
            session = (
                db.query(ClassSession)
                .filter(ClassSession.timetable_entry_id == item["id"], ClassSession.date == today_str)
                .first()
            )
            status_val = "NOT_STARTED"
            session_id = None
            if session:
                session_id = session.id
                if session.status == SessionStatus.COMPLETED or str(session.status).endswith("COMPLETED"):
                    status_val = "COMPLETED"
                    completed_today += 1
                else:
                    status_val = "IN_PROGRESS"
                    in_progress_today += 1
            elif item["start_time"] <= current_time_str <= item["end_time"]:
                status_val = "IN_PROGRESS"
                in_progress_today += 1
            else:
                status_val = "NOT_STARTED"
                not_started_today += 1

            can_mark = not item.get("is_substituted_out", False)

            today_classes.append({
                "timetable_entry_id": item["id"],
                "class_id": item.get("class_id") or (session.timetable_entry.assignment.class_id if (session and session.timetable_entry and session.timetable_entry.assignment) else None),
                "class_name": item.get("class_name") or "",
                "subject_id": item.get("subject_id"),
                "subject_name": item.get("subject_name") or "",
                "subject_code": item.get("subject_code") or "",
                "period_id": item.get("period_id"),
                "period_number": item.get("period_number"),
                "period_name": item.get("period_name") or f"Period {item.get('period_number')}",
                "start_time": item.get("start_time") or "",
                "end_time": item.get("end_time") or "",
                "status": status_val,
                "session_id": session_id,
                "room": item.get("room_no"),
                "is_substituted_out": item.get("is_substituted_out", False),
                "substitute_faculty_name": item.get("substitute_faculty_name"),
                "is_substitute_duty": item.get("is_substitute_duty", False),
                "original_faculty_name": item.get("original_faculty_name"),
                "day_of_week": item.get("day_of_week") or today_weekday,
                "can_mark_attendance": can_mark,
            })

    # Sort today_classes chronologically by start_time
    today_classes.sort(key=lambda x: x.get("start_time") or "00:00")

    # 4. Current & Upcoming
    active_data = get_active_and_upcoming_class(db, fac.id, dt=now_ist)
    current_class = active_data.get("active_class") if active_data.get("has_active_class") else None
    upcoming_class = active_data.get("upcoming_class")

    # Fallback for current/upcoming from today_classes if needed
    if not current_class:
        for tc in today_classes:
            if tc["start_time"] <= current_time_str <= tc["end_time"]:
                current_class = tc
                break

    if not upcoming_class:
        for tc in today_classes:
            if current_time_str < tc["start_time"]:
                upcoming_class = tc
                break

    return {
        "has_teaching_assignments": has_assignments or len(weekly_tt) > 0,
        "faculty_id": fac.id,
        "faculty_name": fac.full_name,
        "department": dept,
        "today_classes": today_classes,
        "current_class": current_class,
        "upcoming_class": upcoming_class,
        "all_teaching_assignments": all_assignments_list,
        "weekly_timetable": weekly_tt,
        "summary": {
            "total_assigned_classes": len(all_assignments_list),
            "today_classes_count": len(today_classes),
            "completed_today": completed_today,
            "in_progress_today": in_progress_today,
            "not_started_today": not_started_today,
        }
    }
'''

target_anchor = "# Module 1 — Department Dashboard Overview"
if target_anchor not in text:
    target_anchor = "# Module 1 -- Department Dashboard Overview"

assert target_anchor in text
text = text.replace(target_anchor, helper_code.strip() + "\n\n" + target_anchor)

# 2. Add "my_teaching" to get_hod_dashboard return dict
target_dict_end = '''        "unmarked_classes": unmarked_classes,
        "faculty_absences_today": absent_faculty_names,
        "active_substitutions_today": subs_list,
    }'''

replacement_dict_end = '''        "unmarked_classes": unmarked_classes,
        "faculty_absences_today": absent_faculty_names,
        "active_substitutions_today": subs_list,
        "my_teaching": _get_hod_my_teaching_data(db, current_user, dept),
    }'''

assert target_dict_end in text
text = text.replace(target_dict_end, replacement_dict_end)

# 3. Add explicit @router.get("/my-teaching") route
my_teaching_route = '''
@router.get("/my-teaching")
def get_hod_my_teaching(
    current_user: User = Depends(require_hod_or_admin),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    return _get_hod_my_teaching_data(db, current_user, dept)
'''

target_students = "# Module 2 — Student & Class Overview"
if target_students not in text:
    target_students = "# Module 2 -- Student & Class Overview"

assert target_students in text
text = text.replace(target_students, my_teaching_route.strip() + "\n\n" + target_students)

# 4. In get_hod_timetable, support only_my_teaching
target_tt_def = '''@router.get("/timetable")
def get_hod_timetable(
    day_of_week: Optional[str] = None,
    class_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    date: Optional[str] = None,  # YYYY-MM-DD
    dept: str = Depends(get_current_hod_department),
    db: Session = Depends(get_db)
):'''

replacement_tt_def = '''@router.get("/timetable")
def get_hod_timetable(
    day_of_week: Optional[str] = None,
    class_id: Optional[int] = None,
    faculty_id: Optional[int] = None,
    only_my_teaching: bool = False,
    date: Optional[str] = None,  # YYYY-MM-DD
    current_user: User = Depends(require_hod_or_admin),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db)
):
    if only_my_teaching and current_user.faculty_profile:
        faculty_id = current_user.faculty_profile.id'''

assert target_tt_def in text
text = text.replace(target_tt_def, replacement_tt_def)

with open('app/api/hod.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('app/api/hod.py successfully patched!')
