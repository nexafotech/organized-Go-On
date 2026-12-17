import os
import sys

def patch_hod_py():
    path = "app/api/hod.py"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Ensure get_ist_now import
    if "from app.engines.timetable_engine import get_ist_now" not in content:
        import_marker = "from app.models.notification import ("
        new_import = "from app.engines.timetable_engine import get_ist_now, normalize_day_name\n" + import_marker
        content = content.replace(import_marker, new_import, 1)

    # 2. Patch get_hod_dashboard to compute ongoing and upcoming classes
    old_dashboard_start = "@router.get(\"/dashboard\")\ndef get_hod_dashboard("
    old_dashboard_end = "    return {\n        \"department\": dept,"
    
    # We will replace the entire get_hod_dashboard body with the enhanced version
    new_dashboard_func = """@router.get("/dashboard")
def get_hod_dashboard(
    current_user: User = Depends(require_hod),
    dept: str = Depends(get_current_hod_department),
    db: Session = Depends(get_db)
):
    now_ist = get_ist_now()
    today_str = now_ist.strftime("%Y-%m-%d")
    today_weekday = now_ist.strftime("%A")
    current_time_str = now_ist.strftime("%H:%M")

    # 1. Total counts
    total_students = db.query(Student).filter(Student.department == dept, Student.is_active == True).count()
    total_faculty = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(
        Faculty.department == dept, Faculty.is_deleted == False, User.is_active == True
    ).count()

    # Classes associated with department
    dept_classes = (
        db.query(ClassSection)
        .join(Student, Student.class_id == ClassSection.id)
        .filter(Student.department == dept)
        .distinct()
        .all()
    )
    total_classes = len(dept_classes)

    # Subjects associated with department
    dept_class_ids = [c.id for c in dept_classes]
    total_subjects = (
        db.query(Subject)
        .join(FacultyAssignment, FacultyAssignment.subject_id == Subject.id)
        .filter(FacultyAssignment.class_id.in_(dept_class_ids))
        .distinct()
        .count()
    ) if dept_class_ids else 0

    # 2. Today's attendance summary
    today_records = (
        db.query(AttendanceRecord)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .filter(Student.department == dept, ClassSession.date == today_str)
        .all()
    )
    total_att_marked = len(today_records)
    present_count = sum(1 for r in today_records if r.status in [AttendanceStatus.PRESENT, "PRESENT"])
    absent_count = sum(1 for r in today_records if r.status in [AttendanceStatus.ABSENT, "ABSENT"])
    od_count = sum(1 for r in today_records if r.status in [AttendanceStatus.OD, "OD"])
    attendance_pct = round((present_count + od_count) / total_att_marked * 100, 1) if total_att_marked > 0 else 0.0

    # 3. Unmarked classes for today
    unmarked_classes = []
    if dept_class_ids:
        today_entries = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == today_weekday.lower(),
                FacultyAssignment.class_id.in_(dept_class_ids)
            )
            .all()
        )
        for entry in today_entries:
            session = (
                db.query(ClassSession)
                .filter(ClassSession.timetable_entry_id == entry.id, ClassSession.date == today_str)
                .first()
            )
            if not session or session.status != SessionStatus.COMPLETED:
                unmarked_classes.append({
                    "entry_id": entry.id,
                    "class_id": entry.assignment.class_id,
                    "class_name": entry.assignment.class_section.name,
                    "period_id": entry.period_id,
                    "period_name": entry.period.name,
                    "start_time": entry.period.start_time,
                    "end_time": entry.period.end_time,
                    "subject_name": entry.assignment.subject.name,
                    "assigned_faculty_name": entry.assignment.display_faculty_name,
                })

    # 4. Faculty absences and active substitutions today
    active_subs_today = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.department == dept,
            FacultySubstitution.date == today_str,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED
        )
        .all()
    )
    absent_faculty_names = list(set([s.absent_faculty.full_name for s in active_subs_today if s.absent_faculty]))

    subs_list = [{
        "id": s.id,
        "period_name": s.period.name if s.period else f"P{s.period_id}",
        "class_name": s.class_section.name if s.class_section else "—",
        "subject_name": s.subject.name if s.subject else "—",
        "absent_faculty_name": s.absent_faculty.full_name if s.absent_faculty else "—",
        "substitute_faculty_name": s.substitute_faculty.full_name if s.substitute_faculty else "—",
        "reason": s.reason,
    } for s in active_subs_today]

    # Map substitutions today by (class_id, period_id)
    sub_map = {}
    for s in active_subs_today:
        sub_map[(s.class_id, s.period_id)] = s

    # 5. Ongoing & Upcoming classes for authorized department today
    ongoing_classes = []
    upcoming_classes = []

    if dept_class_ids:
        today_all_entries = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == today_weekday.lower(),
                FacultyAssignment.class_id.in_(dept_class_ids)
            )
            .order_by(Period.start_time.asc(), Period.period_number.asc(), FacultyAssignment.class_id.asc())
            .all()
        )

        for entry in today_all_entries:
            p = entry.period
            c = entry.assignment.class_section
            s_subj = entry.assignment.subject
            regular_fac = entry.assignment.display_faculty_name

            sub = sub_map.get((entry.assignment.class_id, entry.period_id))
            is_sub = sub is not None
            effective_fac = f"{sub.substitute_faculty.full_name} (Substitute)" if is_sub else regular_fac
            sub_name = sub.substitute_faculty.full_name if is_sub else None

            session = (
                db.query(ClassSession)
                .filter(ClassSession.timetable_entry_id == entry.id, ClassSession.date == today_str)
                .first()
            )
            if session:
                session_status = session.status.value if hasattr(session.status, "value") else str(session.status)
            elif current_time_str > p.end_time:
                session_status = "COMPLETED"
            elif p.start_time <= current_time_str <= p.end_time:
                session_status = "IN_PROGRESS"
            else:
                session_status = "SCHEDULED"

            item = {
                "timetable_entry_id": entry.id,
                "class_id": c.id,
                "class_name": c.name,
                "subject_id": s_subj.id,
                "subject_name": s_subj.name,
                "period_id": p.id,
                "period_number": p.period_number,
                "period_name": p.name,
                "start_time": p.start_time,
                "end_time": p.end_time,
                "scheduled_faculty_name": regular_fac,
                "effective_faculty_name": effective_fac,
                "substitute_faculty_name": sub_name,
                "is_substituted": is_sub,
                "status": session_status,
                "room": entry.room,
            }

            if p.start_time <= current_time_str <= p.end_time:
                ongoing_classes.append(item)
            elif current_time_str < p.start_time:
                upcoming_classes.append(item)

    # 6. Attendance shortage alerts (< 75%)
    policy = db.query(AttendancePolicy).first()
    shortage_thresh = policy.minimum_percentage if policy else 75.0

    all_dept_students = db.query(Student).filter(Student.department == dept, Student.is_active == True).all()
    shortage_count = 0
    for stu in all_dept_students:
        stu_records = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == stu.id).all()
        if stu_records:
            att_present = sum(1 for r in stu_records if r.status in [AttendanceStatus.PRESENT, AttendanceStatus.OD, "PRESENT", "OD"])
            pct = (att_present / len(stu_records)) * 100.0
            if pct < shortage_thresh:
                shortage_count += 1

    # 7. Pending support tickets & unread replies
    open_statuses = [TicketStatus.NEW, TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.WAITING_FOR_HOD]
    pending_tickets = (
        db.query(SupportTicket)
        .filter(SupportTicket.department == dept, SupportTicket.status.in_(open_statuses))
        .count()
    )

    unread_ticket_replies = (
        db.query(TicketMessage)
        .join(SupportTicket, TicketMessage.ticket_id == SupportTicket.id)
        .filter(
            SupportTicket.department == dept,
            TicketMessage.sender_role == "ADMIN",
            TicketMessage.is_read == False
        )
        .count()
    )

    # 8. Unread department notifications
    unread_notifs = (
        db.query(NotificationLog)
        .filter(
            NotificationLog.user_id == current_user.id,
            NotificationLog.is_read == False,
            NotificationLog.is_deleted == False
        )
        .count()
    )

    return {
        "department": dept,
        "hod_name": current_user.faculty_profile.full_name if current_user.faculty_profile else current_user.username,
        "employee_id": current_user.faculty_profile.employee_id if current_user.faculty_profile else None,
        "current_ist_time": current_time_str,
        "metrics": {
            "total_students": total_students,
            "total_faculty": total_faculty,
            "total_classes": total_classes,
            "total_subjects": total_subjects,
            "attendance_shortage_alerts": shortage_count,
            "pending_tickets_count": pending_tickets,
            "unread_ticket_replies_count": unread_ticket_replies,
            "unread_notifications_count": unread_notifs,
        },
        "today_attendance": {
            "date": today_str,
            "weekday": today_weekday,
            "total_marked": total_att_marked,
            "present_count": present_count,
            "absent_count": absent_count,
            "od_count": od_count,
            "attendance_percentage": attendance_pct,
        },
        "ongoing_classes": ongoing_classes,
        "upcoming_classes": upcoming_classes,
        "has_ongoing_class": len(ongoing_classes) > 0,
        "unmarked_classes_count": len(unmarked_classes),
        "unmarked_classes": unmarked_classes,
        "faculty_absences_today": absent_faculty_names,
        "active_substitutions_today": subs_list,
    }
"""
    # Find start and end of get_hod_dashboard in content
    d_start_idx = content.find("@router.get(\"/dashboard\")")
    assert d_start_idx != -1, "get_hod_dashboard not found"
    d_end_marker = "# Module 2 — Student & Class Overview"
    d_end_idx = content.find(d_end_marker, d_start_idx)
    assert d_end_idx != -1, "Module 2 marker not found"

    content = content[:d_start_idx] + new_dashboard_func + "\n\n# ─────────────────────────────────────────────────────────────────────────────\n" + content[d_end_idx:]

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully patched get_hod_dashboard in app/api/hod.py")

if __name__ == "__main__":
    patch_hod_py()
