"""



HOD (Head of Department) API Router.



Implements all 11 HOD Dashboard Modules strictly scoped to the authenticated HOD's department.



"""



from __future__ import annotations



import os



import shutil



import uuid



from datetime import datetime, timezone, timedelta, date as dt_date



from typing import List, Optional, Dict, Any







from fastapi import (



    APIRouter, Request, Depends, HTTPException, status, Query,



    UploadFile, File, Form, Response



)



from fastapi.responses import Response as RawResponse



from pydantic import BaseModel, Field



from sqlalchemy.orm import Session, joinedload



from sqlalchemy import func, or_, and_, desc







from app.core.database import get_db



from app.core.config import settings



from app.api.deps import (



    get_current_user, require_hod, get_current_hod_department,



    require_hod_or_admin, get_current_hod_department_or_admin



)



from app.models.user import User, Faculty, UserRole



from app.services.sync_bus import sync_bus
from app.services.holiday_service import HolidayService
from app.engines.timetable_engine import get_ist_now, normalize_day_name
from app.services.availability_validator import (
    check_faculty_substitution_candidate,
    validate_timetable_slot,
    times_overlap,
)



from app.models.academic import (



    ClassSection, Subject, Period, FacultyAssignment, TimetableEntry,



    assignment_authorized_faculty



)



from app.models.student import Student



from app.engines.attendance_engine import resolve_attendance_marker, resolve_attendance_modifier



from app.models.attendance import (



    ClassSession, AttendanceRecord, SessionStatus, AttendanceStatus



)



from app.models.policy import AttendancePolicy



from app.engines.policy_engine import AttendancePolicyEngine, get_active_policy, _status_counts, _safe_percentage, _calculate_impact_based_percentage



from app.models.audit import AuditLog



from app.engines.timetable_engine import get_ist_now, normalize_day_name



from app.models.notification import (



    NotificationLog, NotificationType, NotificationChannel, NotificationDeliveryStatus



)



from app.models.hod import (
    FacultySubstitution, SubstitutionStatus,
    SupportTicket, TicketCategory, TicketPriority, TicketStatus, TicketMessage,
    DepartmentAnnouncement
)
from app.models.principal import CollegeAnnouncement
from app.services.notification_service import NotificationService



from app.services.hod_export_service import (

    build_hod_attendance_dataset,

    build_hod_substitutions_dataset,

    export_hod_attendance_excel,

    export_hod_attendance_pdf,

    export_hod_substitutions_excel,

    export_hod_substitutions_pdf,

    build_hod_students_dataset,

    export_hod_students_excel,

    export_hod_students_pdf,

)

from app.services.hod_advanced_reports_service import (
    build_hod_filter_options_payload,
    build_hod_faculty_attendance_dataset,
    export_hod_faculty_attendance_excel,
    export_hod_faculty_attendance_pdf,
    build_hod_faculty_substitutions_dataset,
    export_hod_faculty_substitutions_excel,
    export_hod_faculty_substitutions_pdf,
    build_hod_student_advanced_report,
    export_hod_student_advanced_excel,
    export_hod_student_advanced_pdf,
    build_hod_today_absentees_status_report,
)







router = APIRouter(prefix="/hod", tags=["HOD Department Operations"], dependencies=[Depends(require_hod_or_admin)])











# ─────────────────────────────────────────────────────────────────────────────



# Helper Utilities



# ─────────────────────────────────────────────────────────────────────────────







def _add_audit(db: Session, actor_user_id: int, action: str, details: str, target: Optional[str] = None):



    log = AuditLog(user_id=actor_user_id, action=action, target=target, details=details)



    db.add(log)











def _generate_ticket_number(db: Session) -> str:



    """Generates a collision-safe, human-readable ticket reference: GOON-{YEAR}-{00001}."""



    current_year = datetime.now(timezone.utc).year



    prefix = f"GOON-{current_year}-"







    max_ticket = (



        db.query(SupportTicket.ticket_number)



        .filter(SupportTicket.ticket_number.like(f"{prefix}%"))



        .order_by(desc(SupportTicket.id))



        .first()



    )







    if max_ticket and max_ticket[0]:



        try:



            seq_num = int(max_ticket[0].split("-")[-1]) + 1



        except Exception:



            seq_num = 1



    else:



        seq_num = 1







    candidate = f"{prefix}{seq_num:05d}"



    # Collision check loop



    while db.query(SupportTicket).filter(SupportTicket.ticket_number == candidate).first():



        seq_num += 1



        candidate = f"{prefix}{seq_num:05d}"







    return candidate











def _notify_user(db: Session, user_id: int, title: str, body: str, notif_type: str = "GENERAL", channel: str = "GO_ON_ADMIN", route: Optional[str] = None):
    """Creates a persistent in-app notification for a user and dispatches FCM + Web Push."""
    NotificationService.notify_system_user(
        db=db,
        user_id=user_id,
        title=title,
        body=body,
        notif_type=notif_type,
        channel=channel,
        route=route,
        flush_only=True,
    )


# ─────────────────────────────────────────────────────────────────────────────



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



            session_id = None
            has_records = False
            if session:
                session_id = session.id
                has_records = (
                    db.query(AttendanceRecord.id)
                    .filter(AttendanceRecord.session_id == session.id)
                    .limit(1)
                    .first()
                    is not None
                )
            attendance_marked = bool(
                session
                and session.status != SessionStatus.CANCELLED
                and (
                    session.status == SessionStatus.COMPLETED
                    or str(session.status).endswith("COMPLETED")
                    or has_records
                )
            )

            if session and (session.status == SessionStatus.COMPLETED or str(session.status).endswith("COMPLETED")):
                status_val = "COMPLETED"
                completed_today += 1
            elif session and session.status == SessionStatus.CANCELLED:
                status_val = "CANCELLED"
            elif current_time_str > (item.get("end_time") or ""):
                status_val = "COMPLETED"
                completed_today += 1
            elif item["start_time"] <= current_time_str <= item["end_time"]:
                status_val = "IN_PROGRESS"
                in_progress_today += 1
            elif session:
                status_val = "IN_PROGRESS"
                in_progress_today += 1
            else:
                status_val = "NOT_STARTED"
                not_started_today += 1

            is_locked = False
            lock_reason = None
            if item.get("is_substituted_out", False):
                is_locked = True
                lock_reason = f"Substituted to {item.get('substitute_faculty_name') or 'another faculty'}"
            else:
                try:
                    from app.services.holiday_service import HolidayService
                    hs = HolidayService(db)
                    slot_class_id = item.get("class_id") or (session.timetable_entry.assignment.class_id if (session and session.timetable_entry and session.timetable_entry.assignment) else None)
                    hol = hs.is_slot_holiday_exempt(
                        date_str=today_str,
                        department=dept,
                        period_id=item.get("period_id"),
                        class_id=slot_class_id,
                    )
                    if hol:
                        is_locked = True
                        lock_reason = f"Holiday: {hol.title}"
                except Exception:
                    pass
            if not is_locked and (item.get("start_time") or "") and current_time_str < (item.get("start_time") or ""):
                is_locked = True
                lock_reason = f"Attendance opens at {item.get('start_time')}"

            can_mark = not is_locked

            today_classes.append({
                "timetable_entry_id": item["id"],
                "class_id": item.get("class_id") or (session.timetable_entry.assignment.class_id if (session and session.timetable_entry and session.timetable_entry.assignment) else None),
                "class_name": item.get("class_name") or "",
                "department": dept,
                "date": today_str,
                "subject_id": item.get("subject_id"),
                "subject_name": item.get("subject_name") or "",
                "subject_code": item.get("subject_code") or "",
                "period_id": item.get("period_id"),
                "period_number": item.get("period_number"),
                "period_name": item.get("period_name") or f"Period {item.get('period_number')}",
                "start_time": item.get("start_time") or "",
                "end_time": item.get("end_time") or "",
                "status": status_val,
                "attendance_marked": attendance_marked,
                "session_id": session_id,
                "room": item.get("room_no"),
                "is_substituted_out": item.get("is_substituted_out", False),
                "substitute_faculty_name": item.get("substitute_faculty_name"),
                "is_substitute_duty": item.get("is_substitute_duty", False),
                "original_faculty_name": item.get("original_faculty_name"),
                "day_of_week": item.get("day_of_week") or today_weekday,
                "is_locked": is_locked,
                "lock_reason": lock_reason,
                "can_mark_attendance": can_mark,
            })







    # Sort today_classes chronologically by start_time



    today_classes.sort(key=lambda x: x.get("start_time") or "00:00")







    # 4. Current & Upcoming



    active_data = get_active_and_upcoming_class(db, fac.id, dt=now_ist)



    current_class = active_data.get("active_class") if active_data.get("has_active_class") else None

    if current_class:
        active_tt_id = current_class.get("timetable_entry_id")
        matched_tc = next(
            (tc for tc in today_classes if tc.get("timetable_entry_id") == active_tt_id),
            None,
        )
        if matched_tc:
            current_class = matched_tc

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







# Module 1 — Department Dashboard Overview



# ─────────────────────────────────────────────────────────────────────────────


def _compute_hod_today_attendance_and_absentees(db: Session, dept: str, today_str: str) -> Dict[str, Any]:
    """Retrieve today's attendance summary and distinct absent students strictly for one department."""
    today_records = (
        db.query(AttendanceRecord)
        .options(
            joinedload(AttendanceRecord.student).joinedload(Student.class_section),
            joinedload(AttendanceRecord.session)
            .joinedload(ClassSession.timetable_entry)
            .joinedload(TimetableEntry.period),
        )
        .join(Student, AttendanceRecord.student_id == Student.id)
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .filter(
            Student.department == dept,
            Student.is_active == True,
            Student.is_deleted == False,
            ClassSession.date == today_str,
            ClassSession.status != SessionStatus.CANCELLED,
        )
        .all()
    )

    policy = get_active_policy(db)
    counts = _status_counts(today_records, policy)
    total_marked = counts["total"]
    present_count = counts["pure_present"]
    absent_count = counts["absent"]
    od_count = counts["od"]
    attendance_pct = _safe_percentage(counts["present"], total_marked) if total_marked > 0 else 0.0

    absentees_by_student: Dict[int, Dict[str, Any]] = {}
    for rec in today_records:
        if rec.status not in [AttendanceStatus.ABSENT, "ABSENT"]:
            continue
        stu = rec.student
        if not stu or (stu.department or "") != dept:
            continue

        entry = absentees_by_student.get(stu.id)
        if entry is None:
            class_name = stu.class_section.name if stu.class_section else "—"
            entry = {
                "student_id": stu.id,
                "student_name": stu.full_name,
                "roll_number": stu.roll_number,
                "class_id": stu.class_id,
                "class_name": class_name,
                "period_nums": set(),
                "status": "ABSENT",
            }
            absentees_by_student[stu.id] = entry

        sess = rec.session
        tt = sess.timetable_entry if sess else None
        per = tt.period if tt else None
        if per and per.period_number is not None:
            entry["period_nums"].add(int(per.period_number))

    today_absentees: List[Dict[str, Any]] = []
    for item in absentees_by_student.values():
        sorted_periods = sorted(item.pop("period_nums"))
        period_labels = [f"P{p}" for p in sorted_periods]
        if len(period_labels) == 1:
            status_label = f"Absent ({period_labels[0]})"
        elif len(period_labels) > 1:
            status_label = f"Absent ({len(period_labels)} periods: {', '.join(period_labels)})"
        else:
            status_label = "Absent"
        item["periods"] = period_labels
        item["absent_periods_count"] = len(period_labels)
        item["status_label"] = status_label
        today_absentees.append(item)

    today_absentees.sort(key=lambda x: (str(x["class_name"]), str(x["roll_number"]), str(x["student_name"])))

    return {
        "total_marked": total_marked,
        "present_count": present_count,
        "absent_count": absent_count,
        "od_count": od_count,
        "attendance_percentage": attendance_pct,
        "attendance_recorded": total_marked > 0,
        "today_absentees": today_absentees,
        "today_absentees_count": len(today_absentees),
    }


@router.get("/absentees/today")
def get_hod_today_absentees(
    current_user: User = Depends(require_hod_or_admin),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """Returns distinct students marked absent today strictly in the authenticated HOD's department."""
    now_ist = get_ist_now()
    today_str = now_ist.strftime("%Y-%m-%d")
    summary = _compute_hod_today_attendance_and_absentees(db, dept, today_str)
    return {
        "date": today_str,
        "weekday": now_ist.strftime("%A"),
        "department": dept,
        "attendance_recorded": summary["attendance_recorded"],
        "total_marked": summary["total_marked"],
        "absentees_count": summary["today_absentees_count"],
        "absentees": summary["today_absentees"],
    }


@router.get("/dashboard")



def get_hod_dashboard(



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    now_ist = get_ist_now()



    today_str = now_ist.strftime("%Y-%m-%d")



    today_weekday = now_ist.strftime("%A")



    current_time_str = now_ist.strftime("%H:%M")







    # 1. Total counts



    total_students = db.query(Student).filter(
        Student.department == dept,
        Student.is_active == True,
        Student.is_deleted == False,
    ).count()



    total_faculty = db.query(Faculty).join(User, Faculty.user_id == User.id).filter(



        Faculty.department == dept,
        Faculty.is_deleted == False,
        User.is_deleted == False,
        User.is_active == True,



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







    # 2. Today's attendance summary & distinct absent students
    att_today_data = _compute_hod_today_attendance_and_absentees(db, dept, today_str)
    total_att_marked = att_today_data["total_marked"]
    present_count = att_today_data["present_count"]
    absent_count = att_today_data["absent_count"]
    od_count = att_today_data["od_count"]
    attendance_pct = att_today_data["attendance_percentage"]
    attendance_recorded_today = att_today_data["attendance_recorded"]
    today_absentees = att_today_data["today_absentees"]
    today_absentees_count = att_today_data["today_absentees_count"]







    # 3. Substitutions, Today's Classes & Unmarked Classes (chronological & holiday-aware)
    unmarked_classes = []

    # 4. Faculty absences and active substitutions today
    active_subs_today = (
        db.query(FacultySubstitution)
        .filter(
            FacultySubstitution.department == dept,
            FacultySubstitution.date == today_str,
            FacultySubstitution.status == SubstitutionStatus.CONFIRMED,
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

    # 5. Ongoing, Upcoming & Unmarked classes for authorized department today
    ongoing_classes = []
    upcoming_classes = []
    today_classes = []

    if dept_class_ids:
        today_holidays = HolidayService.get_holidays_for_date(db, today_str, department=dept)
        today_all_entries = (
            db.query(TimetableEntry)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
            .filter(
                func.lower(TimetableEntry.day_of_week) == today_weekday.lower(),
                FacultyAssignment.class_id.in_(dept_class_ids),
            )
            .order_by(
                Period.period_number.asc(),
                Period.start_time.asc(),
                ClassSection.name.asc(),
                TimetableEntry.id.asc(),
            )
            .all()
        )

        entry_ids = [e.id for e in today_all_entries]
        session_by_entry: Dict[int, ClassSession] = {}
        sessions_with_records: set[int] = set()
        if entry_ids:
            today_sessions = (
                db.query(ClassSession)
                .filter(
                    ClassSession.timetable_entry_id.in_(entry_ids),
                    ClassSession.date == today_str,
                )
                .order_by(ClassSession.id.asc())
                .all()
            )
            for s_row in today_sessions:
                if not s_row.timetable_entry_id:
                    continue
                prev = session_by_entry.get(s_row.timetable_entry_id)
                if prev is None:
                    session_by_entry[s_row.timetable_entry_id] = s_row
                elif prev.status != SessionStatus.COMPLETED and s_row.status == SessionStatus.COMPLETED:
                    session_by_entry[s_row.timetable_entry_id] = s_row
                elif prev.status == SessionStatus.CANCELLED and s_row.status != SessionStatus.CANCELLED:
                    session_by_entry[s_row.timetable_entry_id] = s_row

            session_ids = [s_row.id for s_row in session_by_entry.values()]
            if session_ids:
                sessions_with_records = {
                    row[0]
                    for row in db.query(AttendanceRecord.session_id)
                    .filter(AttendanceRecord.session_id.in_(session_ids))
                    .distinct()
                    .all()
                }

        for entry in today_all_entries:
            p = entry.period
            c = entry.assignment.class_section
            s_subj = entry.assignment.subject
            regular_fac = entry.assignment.display_faculty_name

            sub = sub_map.get((entry.assignment.class_id, entry.period_id))
            is_sub = sub is not None
            effective_fac = f"{sub.substitute_faculty.full_name} (Substitute)" if (is_sub and sub.substitute_faculty) else regular_fac
            sub_name = sub.substitute_faculty.full_name if (is_sub and sub.substitute_faculty) else None

            is_holiday, h_obj = HolidayService.match_slot_holiday_exempt(
                today_holidays,
                date_str=today_str,
                department=dept,
                period_number=p.period_number if p else None,
            )

            session = session_by_entry.get(entry.id)
            has_records = bool(session and session.id in sessions_with_records)
            is_cancelled_session = bool(session and session.status == SessionStatus.CANCELLED)
            attendance_marked = bool(
                session
                and not is_cancelled_session
                and (session.status == SessionStatus.COMPLETED or has_records)
            )

            if is_holiday or is_cancelled_session:
                session_status = "CANCELLED"
            elif session and session.status == SessionStatus.COMPLETED:
                session_status = "COMPLETED"
            elif current_time_str > p.end_time:
                session_status = "COMPLETED"
            elif p.start_time <= current_time_str <= p.end_time:
                session_status = "IN_PROGRESS"
            else:
                session_status = "UPCOMING"

            item = {
                "timetable_entry_id": entry.id,
                "class_id": c.id,
                "class_name": c.name,
                "academic_year": c.academic_year if hasattr(c, "academic_year") else "",
                "subject_id": s_subj.id,
                "subject_name": s_subj.name,
                "subject_code": s_subj.code if hasattr(s_subj, "code") else "",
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
                "attendance_marked": attendance_marked,
                "session_status": session.status.value if session and hasattr(session.status, "value") else ("NOT_STARTED" if not session else str(session.status)),
                "is_holiday": is_holiday,
                "holiday_title": h_obj.title if h_obj else None,
                "room": entry.room,
            }

            today_classes.append(item)

            if not is_holiday and not is_cancelled_session:
                if p.start_time <= current_time_str <= p.end_time:
                    ongoing_classes.append(item)
                elif current_time_str < p.start_time:
                    upcoming_classes.append(item)

                # Only started or elapsed (live or overdue) non-holiday, non-cancelled classes without attendance await submission today
                if not attendance_marked and current_time_str >= p.start_time:
                    unmarked_classes.append({
                        "entry_id": entry.id,
                        "class_id": c.id,
                        "class_name": c.name,
                        "period_id": p.id,
                        "period_number": p.period_number,
                        "period_name": p.name,
                        "start_time": p.start_time,
                        "end_time": p.end_time,
                        "subject_name": s_subj.name,
                        "assigned_faculty_name": effective_fac,
                        "status": "IN_PROGRESS" if (p.start_time <= current_time_str <= p.end_time) else "OVERDUE",
                    })







    # 6. Attendance shortage alerts (< policy.minimum_percentage) via authoritative policy engine



    policy_engine = AttendancePolicyEngine(db)



    shortage_thresh = policy_engine.policy.minimum_percentage



    dept_shortages = policy_engine.get_student_shortage_list(department=dept)



    shortage_count = len(dept_shortages)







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







    # 8. Unread notifications (authoritative single counting service)
    unread_notifs = NotificationService.get_unread_count(db, current_user.id)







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



            "today_classes_count": len(today_classes),



            "pending_attendance_count": len(unmarked_classes),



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



            "attendance_recorded": attendance_recorded_today,



            "absent_students_count": today_absentees_count,



        },



        "today_absentees": today_absentees,



        "today_absentees_count": today_absentees_count,



        "today_classes": today_classes,



        "today_classes_count": len(today_classes),



        "pending_attendance_count": len(unmarked_classes),



        "ongoing_classes": ongoing_classes,



        "upcoming_classes": upcoming_classes,



        "has_ongoing_class": len(ongoing_classes) > 0,



        "unmarked_classes_count": len(unmarked_classes),



        "unmarked_classes": unmarked_classes,



        "faculty_absences_today": absent_faculty_names,



        "active_substitutions_today": subs_list,



        "my_teaching": _get_hod_my_teaching_data(db, current_user, dept),



    }











# ─────────────────────────────────────────────────────────────────────────────



@router.get("/my-teaching")



def get_hod_my_teaching(



    current_user: User = Depends(require_hod_or_admin),



    db: Session = Depends(get_db)



):



    dept = "Department"



    if current_user.faculty_profile and current_user.faculty_profile.department:



        dept = current_user.faculty_profile.department.strip()



    elif "cse" in (current_user.username or "").lower():



        dept = "CSE Cyber Security"



    return _get_hod_my_teaching_data(db, current_user, dept)







# Module 2 — Student & Class Overview



# ─────────────────────────────────────────────────────────────────────────────







@router.get("/students/export/excel")

def download_hod_students_excel(

    class_id: Optional[int] = None,

    search: Optional[str] = None,

    semester: Optional[str] = None,

    shortage_only: bool = False,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    content = export_hod_students_excel(

        db=db,

        department=dept,

        class_id=class_id,

        search=search,

        shortage_only=shortage_only,

        semester=semester

    )

    today_str = get_ist_now().strftime("%Y-%m-%d")

    scope_str = f"Class_{class_id}" if class_id else "All_Classes"

    filename = f"Go-On_{dept.replace(' ', '_')}_Students_{scope_str}_{today_str}.xlsx"

    return RawResponse(

        content=content,

        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",

        headers={"Content-Disposition": f"attachment; filename={filename}"}

    )





@router.get("/students/export/pdf")

def download_hod_students_pdf(

    class_id: Optional[int] = None,

    search: Optional[str] = None,

    semester: Optional[str] = None,

    shortage_only: bool = False,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    content = export_hod_students_pdf(

        db=db,

        department=dept,

        class_id=class_id,

        search=search,

        shortage_only=shortage_only,

        semester=semester

    )

    today_str = get_ist_now().strftime("%Y-%m-%d")

    scope_str = f"Class_{class_id}" if class_id else "All_Classes"

    filename = f"Go-On_{dept.replace(' ', '_')}_Students_{scope_str}_{today_str}.pdf"

    return RawResponse(

        content=content,

        media_type="application/pdf",

        headers={"Content-Disposition": f"attachment; filename={filename}"}

    )





@router.get("/students")

def get_hod_students(

    class_id: Optional[int] = None,

    search: Optional[str] = None,

    semester: Optional[str] = None,

    shortage_only: bool = False,

    page: int = Query(1, ge=1),

    page_size: int = Query(500, ge=1, le=1000),

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    query = (

        db.query(Student)

        .outerjoin(ClassSection, Student.class_id == ClassSection.id)

        .filter(Student.department == dept, Student.is_active == True, Student.is_deleted == False)

    )







    if class_id:



        query = query.filter(Student.class_id == class_id)



    if semester:



        query = query.filter(Student.semester == semester)



    if search:



        search_term = f"%{search.strip().lower()}%"



        query = query.filter(



            or_(



                func.lower(Student.full_name).like(search_term),



                func.lower(Student.roll_number).like(search_term),



                func.lower(Student.email).like(search_term)



            )



        )







    students = query.order_by(Student.roll_number.asc()).all()







    policy_engine = AttendancePolicyEngine(db)



    shortage_thresh = policy_engine.policy.minimum_percentage



    batch_att = policy_engine.calculate_students_attendance_batch([s.id for s in students])







    student_items = []



    for s in students:



        st_att = batch_att.get(s.id) or policy_engine.calculate_student_attendance(s.id)



        pct = st_att["percentage"]



        total_cls = st_att["total"]



        attended_cls = st_att["present"]



        is_shortage = pct < shortage_thresh and total_cls > 0







        if shortage_only and not is_shortage:



            continue







        student_items.append({



            "id": s.id,



            "roll_number": s.roll_number,



            "full_name": s.full_name,



            "email": s.email,



            "phone": s.phone,



            "class_id": s.class_id,



            "class_name": s.class_section.name if s.class_section else "—",



            "semester": s.semester,



            "department": s.department,



            "attendance_percentage": pct,



            "total_classes": total_cls,



            "attended_classes": attended_cls,



            "is_shortage": is_shortage,



        })







    total_count = len(student_items)



    start_idx = (page - 1) * page_size



    end_idx = start_idx + page_size



    paginated_items = student_items[start_idx:end_idx]







    return {



        "items": paginated_items,



        "total": total_count,



        "page": page,



        "page_size": page_size,



        "total_pages": (total_count + page_size - 1) // page_size if total_count > 0 else 1,



    }











@router.get("/students/{student_id}")



def get_hod_student_detail(



    student_id: int,



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    student = db.query(Student).filter(Student.id == student_id, Student.department == dept).first()



    if not student:



        raise HTTPException(status_code=404, detail="Student not found in your department.")







    recs = (



        db.query(AttendanceRecord, ClassSession)



        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)



        .filter(AttendanceRecord.student_id == student.id)



        .order_by(ClassSession.date.desc())



        .all()



    )







    # Authoritative calculation via AttendancePolicyEngine



    policy_engine = AttendancePolicyEngine(db)



    att_summary = policy_engine.calculate_student_attendance(student.id)



    pct = att_summary["percentage"]



    total_cls = att_summary["total"]



    attended_cls = att_summary["present"]







    # Subject breakdown via policy engine



    subj_list = policy_engine.calculate_all_subjects_attendance(student.id)



    subjects_summary = [



        {



            "subject_name": s.get("subject_name") or s.get("subject_code") or "General Class",



            "attended": s.get("present", 0),



            "total": s.get("total", 0),



            "percentage": s.get("percentage", 0.0),



        }



        for s in subj_list



    ]







    recent_attendance = [{



        "date": sess.date,



        "status": r.status.value if hasattr(r.status, "value") else str(r.status),



        "marked_at": r.marked_at.isoformat() if r.marked_at else None,



        "od_reason": r.od_reason,



        "marked_by": resolve_attendance_marker(r, sess)[0],



        "last_modified_by": resolve_attendance_modifier(r),



        "period": sess.timetable_entry.period.name if (sess.timetable_entry and sess.timetable_entry.period) else "—",



        "subject": sess.timetable_entry.assignment.subject.name if (sess.timetable_entry and sess.timetable_entry.assignment and sess.timetable_entry.assignment.subject) else "—",



    } for r, sess in recs[:15]]







    return {



        "student": {



            "id": student.id,



            "roll_number": student.roll_number,



            "full_name": student.full_name,



            "email": student.email,



            "phone": student.phone,



            "class_name": student.class_section.name if student.class_section else "—",



            "semester": student.semester,



            "department": student.department,



            "avatar_id": student.avatar_id,



        },



        "overall_percentage": pct,



        "attendance_percentage": pct,



        "total_classes": total_cls,



        "attended_classes": attended_cls,



        "subjects": subjects_summary,



        "recent_history": recent_attendance,



    }











@router.get("/classes")



def get_hod_classes(



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    classes = (



        db.query(ClassSection)



        .join(Student, Student.class_id == ClassSection.id)



        .filter(Student.department == dept)



        .distinct()



        .all()



    )







    today_str = get_ist_now().strftime("%Y-%m-%d")

    items = []
    policy = get_active_policy(db)

    for cs in classes:
        student_count = db.query(Student).filter(
            Student.class_id == cs.id,
            Student.department == dept,
            Student.is_active == True,
            Student.is_deleted == False,
        ).count()
        advisor_name = cs.class_advisor.full_name if cs.class_advisor else "Not Assigned"

        # Today's attendance for class
        class_records = (
            db.query(AttendanceRecord)
            .join(Student, AttendanceRecord.student_id == Student.id)
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .filter(
                Student.class_id == cs.id,
                Student.is_active == True,
                Student.is_deleted == False,
                ClassSession.date == today_str,
                ClassSession.status != SessionStatus.CANCELLED,
            )
            .all()
        )
        counts = _status_counts(class_records, policy)
        today_pct = _safe_percentage(counts["present"], counts["total"]) if counts["total"] > 0 else None







        items.append({



            "id": cs.id,



            "name": cs.name,



            "grade_level": cs.grade_level,



            "academic_year": cs.academic_year,



            "advisor_name": advisor_name,



            "student_count": student_count,



            "today_attendance_percentage": today_pct,



        })







    return items











# ─────────────────────────────────────────────────────────────────────────────



# Module 3 — Faculty & Subject Overview



# ─────────────────────────────────────────────────────────────────────────────







@router.get("/faculty")



def get_hod_faculty(



    search: Optional[str] = None,



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    query = (



        db.query(Faculty)



        .join(User, Faculty.user_id == User.id)



        .filter(Faculty.department == dept, Faculty.is_deleted == False, User.is_active == True)



    )



    if search:



        search_term = f"%{search.strip().lower()}%"



        query = query.filter(



            or_(



                func.lower(Faculty.full_name).like(search_term),



                func.lower(Faculty.employee_id).like(search_term)



            )



        )







    faculty_list = query.order_by(Faculty.full_name.asc()).all()







    items = []



    for f in faculty_list:



        # Assigned subjects & classes (primary or secondary authorized)
        assignments = (
            db.query(FacultyAssignment)
            .outerjoin(
                assignment_authorized_faculty,
                assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id,
            )
            .filter(
                or_(
                    FacultyAssignment.faculty_id == f.id,
                    assignment_authorized_faculty.c.faculty_id == f.id,
                )
            )
            .distinct()
            .all()
        )
        subjects = sorted(list(set([a.subject.name for a in assignments if a.subject])))
        classes = sorted(list(set([a.class_section.name for a in assignments if a.class_section])))

        # Weekly workload (primary or secondary authorized)
        workload = (
            db.query(TimetableEntry.id)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .outerjoin(
                assignment_authorized_faculty,
                assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id,
            )
            .filter(
                or_(
                    FacultyAssignment.faculty_id == f.id,
                    assignment_authorized_faculty.c.faculty_id == f.id,
                )
            )
            .distinct()
            .count()
        )







        items.append({



            "id": f.id,



            "employee_id": f.employee_id,



            "full_name": f.full_name,



            "department": f.department,



            "phone": f.phone,



            "avatar_id": f.avatar_id,



            "workload_periods_per_week": workload,



            "assigned_subjects": subjects,



            "assigned_classes": classes,



        })







    return items











@router.get("/faculty/{faculty_id}")



def get_hod_faculty_detail(



    faculty_id: int,



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    faculty = db.query(Faculty).filter(Faculty.id == faculty_id, Faculty.department == dept).first()



    if not faculty:



        raise HTTPException(status_code=404, detail="Faculty member not found in your department.")







    # Permanent assignments



    assignments = db.query(FacultyAssignment).filter(FacultyAssignment.faculty_id == faculty.id).all()



    permanent_assignments = [{



        "id": a.id,



        "class_name": a.class_section.name if a.class_section else "—",



        "subject_code": a.subject.code if a.subject else "—",



        "subject_name": a.subject.name if a.subject else "—",



    } for a in assignments]







    # Weekly timetable



    timetable_entries = (



        db.query(TimetableEntry)



        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)



        .filter(FacultyAssignment.faculty_id == faculty.id)



        .order_by(TimetableEntry.day_of_week.asc(), TimetableEntry.period_id.asc())



        .all()



    )



    weekly_timetable = [{



        "day_of_week": te.day_of_week,



        "period_name": te.period.name,



        "start_time": te.period.start_time,



        "end_time": te.period.end_time,



        "class_name": te.assignment.class_section.name,



        "subject_name": te.assignment.subject.name,



        "room": te.room,



    } for te in timetable_entries]







    # Recent substitutions where this faculty was absent or substitute



    subs = (



        db.query(FacultySubstitution)



        .filter(



            or_(



                FacultySubstitution.absent_faculty_id == faculty.id,



                FacultySubstitution.substitute_faculty_id == faculty.id



            )



        )



        .order_by(FacultySubstitution.date.desc())



        .limit(10)



        .all()



    )



    substitution_history = [{



        "date": s.date,



        "period_name": s.period.name if s.period else f"P{s.period_id}",



        "class_name": s.class_section.name if s.class_section else "—",



        "subject_name": s.subject.name if s.subject else "—",



        "role": "ABSENT" if s.absent_faculty_id == faculty.id else "SUBSTITUTE",



        "other_faculty_name": s.substitute_faculty.full_name if s.absent_faculty_id == faculty.id else s.absent_faculty.full_name,



        "status": s.status.value if hasattr(s.status, "value") else str(s.status),



    } for s in subs]







    return {



        "faculty": {



            "id": faculty.id,



            "employee_id": faculty.employee_id,



            "full_name": faculty.full_name,



            "department": faculty.department,



            "phone": faculty.phone,



            "avatar_id": faculty.avatar_id,



        },



        "workload_periods_per_week": len(timetable_entries),



        "permanent_assignments": permanent_assignments,



        "weekly_timetable": weekly_timetable,



        "recent_substitutions": substitution_history,



    }











@router.get("/subjects")



def get_hod_subjects(



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    classes = (



        db.query(ClassSection)



        .join(Student, Student.class_id == ClassSection.id)



        .filter(Student.department == dept)



        .distinct()



        .all()



    )



    class_ids = [c.id for c in classes]



    if not class_ids:



        return []







    assignments = db.query(FacultyAssignment).filter(FacultyAssignment.class_id.in_(class_ids)).all()



    subjects_dict: Dict[int, Dict[str, Any]] = {}



    for a in assignments:



        s = a.subject



        if not s:



            continue



        if s.id not in subjects_dict:



            subjects_dict[s.id] = {



                "id": s.id,



                "code": s.code,



                "name": s.name,



                "description": s.description,



                "faculty_names": [],



                "classes": [],



                "has_unassigned_class": False,



            }



        if a.faculty:



            if a.faculty.full_name not in subjects_dict[s.id]["faculty_names"]:



                subjects_dict[s.id]["faculty_names"].append(a.faculty.full_name)



        else:



            subjects_dict[s.id]["has_unassigned_class"] = True







        if a.class_section and a.class_section.name not in subjects_dict[s.id]["classes"]:



            subjects_dict[s.id]["classes"].append(a.class_section.name)







    return list(subjects_dict.values())











# ─────────────────────────────────────────────────────────────────────────────



# Module 4 — Timetable Management



# ─────────────────────────────────────────────────────────────────────────────







@router.get("/timetable")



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



        faculty_id = current_user.faculty_profile.id



    classes = (



        db.query(ClassSection)



        .join(Student, Student.class_id == ClassSection.id)



        .filter(Student.department == dept)



        .distinct()



        .all()



    )



    class_ids = [c.id for c in classes]
    if not class_ids:
        return []

    query = (
        db.query(TimetableEntry)
        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
        .join(Period, TimetableEntry.period_id == Period.id)
        .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
        .filter(FacultyAssignment.class_id.in_(class_ids))
    )

    if day_of_week:
        query = query.filter(func.lower(TimetableEntry.day_of_week) == day_of_week.strip().lower())

    if class_id:
        query = query.filter(FacultyAssignment.class_id == class_id)

    if faculty_id:
        auth_assignment_ids = db.query(assignment_authorized_faculty.c.assignment_id).filter(
            assignment_authorized_faculty.c.faculty_id == faculty_id
        )
        query = query.filter(
            or_(
                FacultyAssignment.faculty_id == faculty_id,
                FacultyAssignment.id.in_(auth_assignment_ids),
            )
        )

    entries = (
        query.order_by(Period.period_number.asc(), Period.start_time.asc(), ClassSection.name.asc())
        .all()
    )







    # Lookup active substitutions for effective date



    today_ist = get_ist_now()



    eff_date = date



    if not eff_date:



        if not day_of_week or normalize_day_name(day_of_week) == normalize_day_name(today_ist.strftime("%A")):



            eff_date = today_ist.strftime("%Y-%m-%d")







    active_subs_by_period_class: Dict[str, FacultySubstitution] = {}



    if eff_date:



        subs = (



            db.query(FacultySubstitution)



            .filter(



                FacultySubstitution.department == dept,



                FacultySubstitution.date == eff_date,



                FacultySubstitution.status == SubstitutionStatus.CONFIRMED



            )



            .all()



        )



        for s in subs:



            key = f"{s.period_id}_{s.class_id}"



            active_subs_by_period_class[key] = s







    result = []



    for te in entries:



        regular_faculty = te.assignment.display_faculty_name if te.assignment else "Pending"



        effective_faculty = regular_faculty



        is_substituted = False



        substitution_info = None







        sub_key = f"{te.period_id}_{te.assignment.class_id}"



        if sub_key in active_subs_by_period_class:



            sub = active_subs_by_period_class[sub_key]



            is_substituted = True



            effective_faculty = f"{sub.substitute_faculty.full_name} (Substitute)"



            substitution_info = {



                "substitution_id": sub.id,



                "absent_faculty_name": sub.absent_faculty.full_name if sub.absent_faculty else "—",



                "substitute_faculty_name": sub.substitute_faculty.full_name if sub.substitute_faculty else "—",



                "reason": sub.reason,



            }







        result.append({



            "id": te.id,



            "day_of_week": te.day_of_week,



            "period_id": te.period_id,



            "period_name": te.period.name,



            "period_number": te.period.period_number,



            "start_time": te.period.start_time,



            "end_time": te.period.end_time,



            "class_id": te.assignment.class_id,



            "class_name": te.assignment.class_section.name,



            "academic_year": te.assignment.class_section.academic_year if te.assignment and te.assignment.class_section else "—",



            "subject_id": te.assignment.subject_id,



            "subject_name": te.assignment.subject.name,



            "subject_code": te.assignment.subject.code if te.assignment and te.assignment.subject else "—",



            "faculty_employee_id": te.assignment.faculty.employee_id if te.assignment and te.assignment.faculty else None,



            "room": te.room or "—",



            "regular_faculty": regular_faculty,



            "effective_faculty": effective_faculty,



            "is_substituted": is_substituted,



            "substitution": substitution_info,



        })







    # Detect simultaneous faculty assignment conflicts across overlapping periods
    for r in result:
        r["has_conflict"] = False
        r["conflict_detail"] = None

    for i in range(len(result)):
        r1 = result[i]
        fac1 = r1.get("effective_faculty")
        day1 = (r1.get("day_of_week") or "").upper()
        if not fac1 or fac1 in ("Pending", "—"):
            continue
        for j in range(i + 1, len(result)):
            r2 = result[j]
            fac2 = r2.get("effective_faculty")
            day2 = (r2.get("day_of_week") or "").upper()
            if not fac2 or fac2 in ("Pending", "—"):
                continue
            if day1 == day2 and fac1 == fac2 and r1.get("class_id") != r2.get("class_id"):
                if r1.get("period_id") == r2.get("period_id") or times_overlap(
                    r1.get("start_time"), r1.get("end_time"), r2.get("start_time"), r2.get("end_time")
                ):
                    r1["has_conflict"] = True
                    r1["conflict_detail"] = f"Simultaneous Assignment: {fac1} is assigned to multiple classes in {r1.get('period_name')} ({r1.get('start_time')} - {r1.get('end_time')})."
                    r2["has_conflict"] = True
                    r2["conflict_detail"] = f"Simultaneous Assignment: {fac2} is assigned to multiple classes in {r2.get('period_name')} ({r2.get('start_time')} - {r2.get('end_time')})."

    day_order = {"MONDAY": 1, "TUESDAY": 2, "WEDNESDAY": 3, "THURSDAY": 4, "FRIDAY": 5, "SATURDAY": 6, "SUNDAY": 7}
    result.sort(
        key=lambda r: (
            day_order.get((r.get("day_of_week") or "").strip().upper(), 8),
            r.get("period_number") or 0,
            r.get("start_time") or "",
            r.get("class_name") or "",
        )
    )
    return result







# ─────────────────────────────────────────────────────────────────────────────



# Module 5 — Attendance Monitoring



# ─────────────────────────────────────────────────────────────────────────────







@router.get("/attendance/summary")



def get_hod_attendance_summary(



    date: Optional[str] = None,



    start_date: Optional[str] = None,



    end_date: Optional[str] = None,



    class_id: Optional[int] = None,



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    query = (
        db.query(AttendanceRecord, ClassSession, Student)
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .filter(
            Student.department == dept,
            Student.is_active == True,
            Student.is_deleted == False,
            ClassSession.status != SessionStatus.CANCELLED,
        )
    )







    if date:



        query = query.filter(ClassSession.date == date)



    else:



        if start_date:



            query = query.filter(ClassSession.date >= start_date)



        if end_date:



            query = query.filter(ClassSession.date <= end_date)







    if class_id:



        query = query.filter(Student.class_id == class_id)







    records = query.all()



    policy_engine = AttendancePolicyEngine(db)



    valid_recs = [r for r, _, _ in records]



    counts = _status_counts(valid_recs, policy_engine.policy)



    calc_mode = getattr(policy_engine.policy, "calculation_mode", "RECORD_BASED")



    if calc_mode == "IMPACT_BASED":



        pct = _calculate_impact_based_percentage(valid_recs, policy_engine.policy, db=db)



    else:



        pct = _safe_percentage(counts["present"], counts["total"])







    total_marked = counts["total"]



    present_cnt = counts["present"]



    absent_cnt = counts["absent"]



    od_cnt = counts["od"]







    return {



        "department": dept,



        "total_marked": total_marked,



        "present_count": present_cnt,



        "pure_present_count": max(0, present_cnt - od_cnt),



        "absent_count": absent_cnt,



        "od_count": od_cnt,



        "attendance_percentage": pct,



    }











@router.get("/attendance/shortage-list")



def get_hod_attendance_shortage_list(



    threshold: Optional[float] = None,



    class_id: Optional[int] = None,



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    policy_engine = AttendancePolicyEngine(db)



    if threshold is None:



        threshold = policy_engine.policy.minimum_percentage







    engine_items = policy_engine.get_student_shortage_list(



        class_id=class_id,



        department=dept,



        threshold=threshold



    )



    shortage_list = []



    for item in engine_items:



        st = db.query(Student).filter(Student.id == item["student_id"]).first()



        shortage_list.append({



            "id": item["student_id"],



            "roll_number": item["register_number"],



            "full_name": item["student_name"],



            "class_name": (st.class_section.name if (st and st.class_section) else "—"),



            "attended": item["present_periods"],



            "total": item["total_periods"],



            "percentage": item["percentage"],



            "deficit": item["shortage_margin"],



        })



    return {



        "threshold": threshold,



        "total_shortage_students": len(shortage_list),



        "items": shortage_list,



    }











# ─────────────────────────────────────────────────────────────────────────────



# Module 6 — Faculty Substitution Management (Critical)



# ─────────────────────────────────────────────────────────────────────────────







def _parse_dates_input(dates_str: Optional[str], start_date: Optional[str] = None, end_date: Optional[str] = None) -> List[str]:



    """



    Parses date inputs supporting all 3 date-selection methods:



    1. Single date (e.g. '2026-11-05')



    2. Continuous date range (start_date to end_date)



    3. Multiple individual non-consecutive dates (comma-separated, e.g. '2026-11-05,2026-11-07,2026-11-12')



    """



    date_set = set()



    if dates_str:



        parts = [d.strip() for d in dates_str.split(",") if d.strip()]



        for p in parts:



            try:



                # Validate format



                datetime.strptime(p, "%Y-%m-%d")



                date_set.add(p)



            except ValueError:



                pass







    if start_date and end_date:



        try:



            s_dt = datetime.strptime(start_date, "%Y-%m-%d").date()



            e_dt = datetime.strptime(end_date, "%Y-%m-%d").date()



            if s_dt <= e_dt:



                curr = s_dt



                while curr <= e_dt:



                    date_set.add(curr.isoformat())



                    curr += timedelta(days=1)



        except ValueError:



            pass







    return sorted(list(date_set))











@router.get("/substitutions/affected-periods")



def get_affected_periods_for_absence(



    faculty_id: int,



    dates: Optional[str] = None,



    start_date: Optional[str] = None,



    end_date: Optional[str] = None,



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    faculty = db.query(Faculty).filter(Faculty.id == faculty_id, Faculty.department == dept).first()



    if not faculty:



        raise HTTPException(status_code=404, detail="Faculty member not found in your department.")







    date_list = _parse_dates_input(dates, start_date, end_date)



    if not date_list:



        raise HTTPException(status_code=400, detail="Please select at least one valid date (YYYY-MM-DD).")







    affected_periods = []



    for d_str in date_list:



        try:



            d_obj = datetime.strptime(d_str, "%Y-%m-%d").date()



        except ValueError:



            continue







        weekday_name = d_obj.strftime("%A")







        # Find all timetable entries assigned to this faculty on this weekday (primary or secondary)



        entries = (



            db.query(TimetableEntry)



            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)



            .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)



            .filter(



                TimetableEntry.day_of_week == weekday_name,



                or_(



                    FacultyAssignment.faculty_id == faculty.id,



                    assignment_authorized_faculty.c.faculty_id == faculty.id



                )



            )



            .distinct()



            .order_by(TimetableEntry.period_id.asc())



            .all()



        )







        for te in entries:



            # Check if already substituted on that date



            existing_sub = (



                db.query(FacultySubstitution)



                .filter(



                    FacultySubstitution.date == d_str,



                    FacultySubstitution.period_id == te.period_id,



                    FacultySubstitution.class_id == te.assignment.class_id,



                    FacultySubstitution.status == SubstitutionStatus.CONFIRMED



                )



                .first()



            )







            affected_periods.append({



                "date": d_str,



                "day_of_week": weekday_name,



                "timetable_entry_id": te.id,



                "period_id": te.period_id,



                "period_name": te.period.name,



                "start_time": te.period.start_time,



                "end_time": te.period.end_time,



                "class_id": te.assignment.class_id,



                "class_name": te.assignment.class_section.name,



                "subject_id": te.assignment.subject_id,



                "subject_name": te.assignment.subject.name,



                "already_substituted": existing_sub is not None,



                "substitution_id": existing_sub.id if existing_sub else None,



                "existing_substitute_id": existing_sub.substitute_faculty_id if existing_sub else None,



                "existing_substitute_name": existing_sub.substitute_faculty.full_name if existing_sub else None,



                "substitution_status": existing_sub.status.value if existing_sub else None,



                "substitution_reason": existing_sub.reason if existing_sub else None,



            })







    return {



        "absent_faculty_id": faculty.id,



        "absent_faculty_name": faculty.full_name,



        "selected_dates": date_list,



        "total_affected_periods": len(affected_periods),



        "periods": affected_periods,



    }











def times_overlap(start1: str, end1: str, start2: str, end2: str) -> bool:



    """True if interval [start1, end1) overlaps with [start2, end2)."""



    if not (start1 and end1 and start2 and end2):



        return False



    return max(start1, start2) < min(end1, end2)











def check_faculty_substitution_availability(
    db: Session,
    candidate_faculty_id: int,
    target_date: str,
    target_period_id: int,
    absent_faculty_id: Optional[int] = None
) -> tuple[bool, str, Optional[str]]:
    """
    Evaluates whether candidate_faculty_id can genuinely take a substitution duty.
    Delegates to the unified availability validator service.
    Returns: (is_available: bool, availability_status: str, conflict_reason: Optional[str])
    """
    is_avail, avail_status, conflict_reason, _ = check_faculty_substitution_candidate(
        db=db,
        candidate_faculty_id=candidate_faculty_id,
        target_date=target_date,
        target_period_id=target_period_id,
        absent_faculty_id=absent_faculty_id
    )
    return (is_avail, avail_status, conflict_reason)







@router.get("/substitutions/available-substitutes")



def get_available_substitutes(



    date: str,



    period_id: int,



    absent_faculty_id: int,



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    try:



        d_obj = datetime.strptime(date, "%Y-%m-%d").date()



    except ValueError:



        raise HTTPException(status_code=400, detail="Invalid date format. Expected YYYY-MM-DD.")







    weekday_name = d_obj.strftime("%A")







    # Fetch active, non-deleted faculty in department excluding the absent one



    faculty_candidates = (



        db.query(Faculty)



        .join(User, Faculty.user_id == User.id)



        .filter(



            Faculty.department == dept,



            Faculty.id != absent_faculty_id,



            Faculty.is_deleted == False,



            User.is_active == True



        )



        .all()



    )







    results = []



    for fac in faculty_candidates:



        is_avail, avail_status, conflict_reason = check_faculty_substitution_availability(



            db=db,



            candidate_faculty_id=fac.id,



            target_date=date,



            target_period_id=period_id,



            absent_faculty_id=absent_faculty_id



        )







        # Calculate daily workload for candidate on this weekday



        daily_workload = (



            db.query(TimetableEntry)



            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)



            .outerjoin(assignment_authorized_faculty, assignment_authorized_faculty.c.assignment_id == FacultyAssignment.id)



            .filter(



                func.lower(TimetableEntry.day_of_week) == weekday_name.lower(),



                or_(



                    FacultyAssignment.faculty_id == fac.id,



                    assignment_authorized_faculty.c.faculty_id == fac.id



                )



            )



            .count()



        )







        results.append({



            "faculty_id": fac.id,



            "employee_id": fac.employee_id,



            "full_name": fac.full_name,
            "department": fac.department,



            "is_available": is_avail,



            "availability_status": avail_status,



            "conflict_reason": conflict_reason,



            "daily_workload_periods": daily_workload,



            "is_recommended": is_avail and daily_workload < 4,



        })







    # Sort available and lower workload first



    results.sort(key=lambda x: (not x["is_available"], x["daily_workload_periods"]))



    return results











class SubstitutionAssignmentItem(BaseModel):



    date: str



    period_id: int



    class_id: int



    subject_id: int



    timetable_entry_id: Optional[int] = None



    substitute_faculty_id: int



    reason: Optional[str] = "Faculty absence"











class CreateSubstitutionsRequest(BaseModel):



    absent_faculty_id: int



    assignments: List[SubstitutionAssignmentItem]











@router.post("/substitutions")



def create_faculty_substitutions(



    data: CreateSubstitutionsRequest,



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    absent_faculty = db.query(Faculty).filter(Faculty.id == data.absent_faculty_id, Faculty.department == dept).first()



    if not absent_faculty:



        raise HTTPException(status_code=404, detail="Absent faculty member not found in your department.")







    if not data.assignments:



        raise HTTPException(status_code=400, detail="No substitution assignments provided.")







    created_substitutions = []



    for item in data.assignments:



        # Validate substitute faculty profile



        sub_fac = db.query(Faculty).filter(Faculty.id == item.substitute_faculty_id).first()



        if not sub_fac:



            raise HTTPException(status_code=404, detail=f"Substitute faculty ID {item.substitute_faculty_id} not found.")







        # Revalidate availability server-side



        is_avail, avail_status, conflict_reason = check_faculty_substitution_availability(



            db=db,



            candidate_faculty_id=item.substitute_faculty_id,



            target_date=item.date,



            target_period_id=item.period_id,



            absent_faculty_id=data.absent_faculty_id



        )



        if not is_avail:



            raise HTTPException(



                status_code=400,



                detail=f"Conflict for candidate {sub_fac.full_name}: {conflict_reason}"



            )







        # Check existing active substitution on that date and period for this class



        existing = (



            db.query(FacultySubstitution)



            .filter(



                FacultySubstitution.date == item.date,



                FacultySubstitution.period_id == item.period_id,



                FacultySubstitution.class_id == item.class_id,



                FacultySubstitution.status == SubstitutionStatus.CONFIRMED



            )



            .first()



        )



        if existing:



            raise HTTPException(



                status_code=400,



                detail=f"A substitution already exists for Period {item.period_id} on {item.date}."



            )







        # Resolve timetable_entry_id if not supplied



        tt_entry_id = item.timetable_entry_id



        if not tt_entry_id:



            d_obj = datetime.strptime(item.date, "%Y-%m-%d").date()



            w_name = d_obj.strftime("%A")



            matching_te = (



                db.query(TimetableEntry)



                .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)



                .filter(



                    func.lower(TimetableEntry.day_of_week) == w_name.lower(),



                    TimetableEntry.period_id == item.period_id,



                    FacultyAssignment.class_id == item.class_id



                )



                .first()



            )



            if matching_te:



                tt_entry_id = matching_te.id







        sub_record = FacultySubstitution(



            department=dept,



            absent_faculty_id=data.absent_faculty_id,



            substitute_faculty_id=item.substitute_faculty_id,



            date=item.date,



            period_id=item.period_id,



            class_id=item.class_id,



            subject_id=item.subject_id,



            timetable_entry_id=tt_entry_id,



            reason=item.reason,



            status=SubstitutionStatus.CONFIRMED,



            created_by_user_id=current_user.id,



            created_at=datetime.now(timezone.utc),



        )



        db.add(sub_record)



        created_substitutions.append(sub_record)







    db.commit()



    for s in created_substitutions:



        db.refresh(s)







    for s in created_substitutions:



        _add_audit(



            db, current_user.id, "CREATE_SUBSTITUTION",



            f"Created substitution for {s.absent_faculty.full_name} by {s.substitute_faculty.full_name} on {s.date} P{s.period_id}",



            target=str(s.id)



        )



    db.commit()







    # Trigger authoritative substitution notifications strictly after transaction is committed



    from app.services.notification_service import NotificationService



    NotificationService.dispatch_substitution_created(db, [s.id for s in created_substitutions])







    sync_bus.publish(entity="substitutions", action="CREATE", department=dept, count=len(created_substitutions))







    return {



        "message": f"Successfully created {len(created_substitutions)} substitution assignment(s).",



        "count": len(created_substitutions),



        "substitutions": [



            {



                "id": s.id,



                "date": s.date,



                "period_id": s.period_id,



                "class_id": s.class_id,



                "subject_id": s.subject_id,



                "timetable_entry_id": s.timetable_entry_id,



                "absent_faculty_id": s.absent_faculty_id,



                "absent_faculty_name": s.absent_faculty.full_name if s.absent_faculty else "Unknown",



                "substitute_faculty_id": s.substitute_faculty_id,



                "substitute_faculty_name": s.substitute_faculty.full_name if s.substitute_faculty else "Unknown",



                "status": s.status.value if hasattr(s.status, "value") else str(s.status),



                "reason": s.reason



            }



            for s in created_substitutions



        ]



    }











@router.get("/substitutions")



def get_hod_substitutions(



    scope: str = Query("all", pattern="^(all|today|upcoming|past|cancelled)$"),



    date: Optional[str] = None,



    faculty_id: Optional[int] = None,



    class_id: Optional[int] = None,



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    query = db.query(FacultySubstitution).filter(FacultySubstitution.department == dept)







    today_str = get_ist_now().strftime("%Y-%m-%d")







    if scope == "today":



        query = query.filter(FacultySubstitution.date == today_str, FacultySubstitution.status == SubstitutionStatus.CONFIRMED)



    elif scope == "upcoming":



        query = query.filter(FacultySubstitution.date > today_str, FacultySubstitution.status == SubstitutionStatus.CONFIRMED)



    elif scope == "past":



        query = query.filter(FacultySubstitution.date < today_str, FacultySubstitution.status == SubstitutionStatus.CONFIRMED)



    elif scope == "cancelled":



        query = query.filter(FacultySubstitution.status == SubstitutionStatus.CANCELLED)







    if date:



        query = query.filter(FacultySubstitution.date == date)



    if faculty_id:



        query = query.filter(



            or_(



                FacultySubstitution.absent_faculty_id == faculty_id,



                FacultySubstitution.substitute_faculty_id == faculty_id



            )



        )



    if class_id:



        query = query.filter(FacultySubstitution.class_id == class_id)







    subs = (



        query.order_by(FacultySubstitution.date.desc(), FacultySubstitution.period_id.asc())



        .all()



    )







    return [{



        "id": s.id,



        "date": s.date,



        "period_id": s.period_id,



        "period_name": s.period.name if s.period else f"P{s.period_id}",



        "class_id": s.class_id,



        "class_name": s.class_section.name if s.class_section else "—",



        "subject_id": s.subject_id,



        "subject_name": s.subject.name if s.subject else "—",



        "absent_faculty_id": s.absent_faculty_id,



        "absent_faculty_name": s.absent_faculty.full_name if s.absent_faculty else "—",



        "substitute_faculty_id": s.substitute_faculty_id,



        "substitute_faculty_name": s.substitute_faculty.full_name if s.substitute_faculty else "—",



        "reason": s.reason,



        "status": s.status.value if hasattr(s.status, "value") else str(s.status),



        "created_at": s.created_at.isoformat() if s.created_at else None,



        "cancelled_at": s.cancelled_at.isoformat() if s.cancelled_at else None,



        "cancellation_reason": s.cancellation_reason,



    } for s in subs]











class CancelSubstitutionRequest(BaseModel):



    reason: str = "Substitution cancelled by HOD"











@router.post("/substitutions/{substitution_id}/cancel")



def cancel_faculty_substitution(



    substitution_id: int,



    data: CancelSubstitutionRequest,



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    sub = (



        db.query(FacultySubstitution)



        .filter(FacultySubstitution.id == substitution_id, FacultySubstitution.department == dept)



        .first()



    )



    if not sub:



        raise HTTPException(status_code=404, detail="Substitution record not found.")







    if sub.status == SubstitutionStatus.CANCELLED:



        raise HTTPException(status_code=400, detail="This substitution is already cancelled.")







    sub.status = SubstitutionStatus.CANCELLED



    sub.cancelled_at = datetime.now(timezone.utc)



    sub.cancelled_by_user_id = current_user.id



    sub.cancellation_reason = data.reason







    _add_audit(



        db, current_user.id, "CANCEL_SUBSTITUTION",



        f"Cancelled substitution #{sub.id} ({sub.date} P{sub.period_id}) for {sub.absent_faculty.full_name}. Reason: {data.reason}",



        target=f"SubID #{sub.id}"



    )



    db.commit()







    # Trigger authoritative cancellation notifications strictly after transaction is committed



    from app.services.notification_service import NotificationService



    NotificationService.dispatch_substitution_cancelled(db, sub.id)







    sync_bus.publish(entity="substitutions", action="CANCEL", entity_id=sub.id, department=dept)







    return {"message": "Faculty substitution successfully cancelled.", "substitution_id": sub.id}











# ─────────────────────────────────────────────────────────────────────────────



# Module 7 — Reports & Exports

# ─────────────────────────────────────────────────────────────────────────────



@router.get("/reports/filter-options")
def get_hod_reports_filter_options(
    class_id: Optional[int] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """Provides authoritative, dynamic filter choices scoped strictly to the HOD's department."""
    return build_hod_filter_options_payload(db=db, department=dept, class_id=class_id)





@router.get("/reports/attendance/preview")

def get_hod_attendance_report_preview(

    from_date: Optional[str] = None,

    to_date: Optional[str] = None,

    date: Optional[str] = None,

    class_id: Optional[int] = None,

    year: Optional[str] = None,

    subject_id: Optional[int] = None,

    faculty_id: Optional[int] = None,

    status: Optional[str] = None,

    search: Optional[str] = None,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    """Returns live JSON preview of department attendance report with KPI metrics, class summaries, and logs."""

    f_date = from_date or date or get_ist_now().strftime("%Y-%m-%d")

    t_date = to_date or f_date

    if t_date < f_date:

        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")

    

    return build_hod_attendance_dataset(

        db=db,

        department=dept,

        from_date=f_date,

        to_date=t_date,

        class_id=class_id,

        year=year,

        subject_id=subject_id,

        faculty_id=faculty_id,

        status=status,

        search=search

    )





@router.get("/reports/substitutions/preview")

def get_hod_substitutions_report_preview(

    from_date: Optional[str] = None,

    to_date: Optional[str] = None,

    class_id: Optional[int] = None,

    original_faculty_id: Optional[int] = None,

    substitute_faculty_id: Optional[int] = None,

    subject_id: Optional[int] = None,

    status: Optional[str] = None,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    """Returns live JSON preview of department faculty substitution history."""

    if from_date and to_date and to_date < from_date:

        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")

    

    return build_hod_substitutions_dataset(

        db=db,

        department=dept,

        from_date=from_date,

        to_date=to_date,

        class_id=class_id,

        original_faculty_id=original_faculty_id,

        substitute_faculty_id=substitute_faculty_id,

        subject_id=subject_id,

        status=status

    )





@router.get("/reports/attendance/excel")

def download_hod_attendance_excel(

    date: Optional[str] = None,

    date_str: Optional[str] = None,

    from_date: Optional[str] = None,

    to_date: Optional[str] = None,

    class_id: Optional[int] = None,

    year: Optional[str] = None,

    subject_id: Optional[int] = None,

    faculty_id: Optional[int] = None,

    status: Optional[str] = None,

    search: Optional[str] = None,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    f_date = from_date or date or date_str or get_ist_now().strftime("%Y-%m-%d")

    t_date = to_date or f_date

    if t_date < f_date:

        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")



    content = export_hod_attendance_excel(

        db=db,

        department=dept,

        from_date=f_date,

        to_date=t_date,

        class_id=class_id,

        year=year,

        subject_id=subject_id,

        faculty_id=faculty_id,

        status=status,

        search=search

    )

    date_part = f"{f_date}_to_{t_date}" if f_date != t_date else f_date

    filename = f"Go-On_{dept.replace(' ', '_')}_Attendance_{date_part}.xlsx"

    return RawResponse(

        content=content,

        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",

        headers={"Content-Disposition": f"attachment; filename={filename}"}

    )





@router.get("/reports/attendance/pdf")

def download_hod_attendance_pdf(

    date: Optional[str] = None,

    date_str: Optional[str] = None,

    from_date: Optional[str] = None,

    to_date: Optional[str] = None,

    class_id: Optional[int] = None,

    year: Optional[str] = None,

    subject_id: Optional[int] = None,

    faculty_id: Optional[int] = None,

    status: Optional[str] = None,

    search: Optional[str] = None,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    f_date = from_date or date or date_str or get_ist_now().strftime("%Y-%m-%d")

    t_date = to_date or f_date

    if t_date < f_date:

        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")



    content = export_hod_attendance_pdf(

        db=db,

        department=dept,

        from_date=f_date,

        to_date=t_date,

        class_id=class_id,

        year=year,

        subject_id=subject_id,

        faculty_id=faculty_id,

        status=status,

        search=search

    )

    date_part = f"{f_date}_to_{t_date}" if f_date != t_date else f_date

    filename = f"Go-On_{dept.replace(' ', '_')}_Attendance_{date_part}.pdf"

    return RawResponse(

        content=content,

        media_type="application/pdf",

        headers={"Content-Disposition": f"attachment; filename={filename}"}

    )





@router.get("/reports/attendance")

def download_hod_attendance_dispatcher(

    format: str = "pdf",

    date: Optional[str] = None,

    date_str: Optional[str] = None,

    from_date: Optional[str] = None,

    to_date: Optional[str] = None,

    class_id: Optional[int] = None,

    year: Optional[str] = None,

    subject_id: Optional[int] = None,

    faculty_id: Optional[int] = None,

    status: Optional[str] = None,

    search: Optional[str] = None,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    if format.lower() in ("excel", "xlsx"):

        return download_hod_attendance_excel(

            date=date, date_str=date_str, from_date=from_date, to_date=to_date,

            class_id=class_id, year=year, subject_id=subject_id, faculty_id=faculty_id,

            status=status, search=search, dept=dept, db=db

        )

    return download_hod_attendance_pdf(

        date=date, date_str=date_str, from_date=from_date, to_date=to_date,

        class_id=class_id, year=year, subject_id=subject_id, faculty_id=faculty_id,

        status=status, search=search, dept=dept, db=db

    )





@router.get("/reports/substitutions/excel")

def download_hod_substitutions_excel(

    from_date: Optional[str] = None,

    to_date: Optional[str] = None,

    class_id: Optional[int] = None,

    original_faculty_id: Optional[int] = None,

    substitute_faculty_id: Optional[int] = None,

    subject_id: Optional[int] = None,

    status: Optional[str] = None,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    if from_date and to_date and to_date < from_date:

        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")



    content = export_hod_substitutions_excel(

        db=db,

        department=dept,

        from_date=from_date,

        to_date=to_date,

        class_id=class_id,

        original_faculty_id=original_faculty_id,

        substitute_faculty_id=substitute_faculty_id,

        subject_id=subject_id,

        status=status

    )

    today_str = get_ist_now().strftime("%Y-%m-%d")

    filename = f"Go-On_{dept.replace(' ', '_')}_Substitutions_{today_str}.xlsx"

    return RawResponse(

        content=content,

        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",

        headers={"Content-Disposition": f"attachment; filename={filename}"}

    )





@router.get("/reports/substitutions/pdf")

def download_hod_substitutions_pdf(

    from_date: Optional[str] = None,

    to_date: Optional[str] = None,

    class_id: Optional[int] = None,

    original_faculty_id: Optional[int] = None,

    substitute_faculty_id: Optional[int] = None,

    subject_id: Optional[int] = None,

    status: Optional[str] = None,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    if from_date and to_date and to_date < from_date:

        raise HTTPException(status_code=400, detail="To Date cannot be earlier than From Date")



    content = export_hod_substitutions_pdf(

        db=db,

        department=dept,

        from_date=from_date,

        to_date=to_date,

        class_id=class_id,

        original_faculty_id=original_faculty_id,

        substitute_faculty_id=substitute_faculty_id,

        subject_id=subject_id,

        status=status

    )

    today_str = get_ist_now().strftime("%Y-%m-%d")

    filename = f"Go-On_{dept.replace(' ', '_')}_Substitutions_{today_str}.pdf"

    return RawResponse(

        content=content,

        media_type="application/pdf",

        headers={"Content-Disposition": f"attachment; filename={filename}"}

    )





@router.get("/reports/substitutions")

def download_hod_substitutions_dispatcher(

    format: str = "pdf",

    from_date: Optional[str] = None,

    to_date: Optional[str] = None,

    class_id: Optional[int] = None,

    original_faculty_id: Optional[int] = None,

    substitute_faculty_id: Optional[int] = None,

    subject_id: Optional[int] = None,

    status: Optional[str] = None,

    dept: str = Depends(get_current_hod_department_or_admin),

    db: Session = Depends(get_db)

):

    if format.lower() in ("excel", "xlsx"):

        return download_hod_substitutions_excel(

            from_date=from_date, to_date=to_date, class_id=class_id,

            original_faculty_id=original_faculty_id, substitute_faculty_id=substitute_faculty_id,

            subject_id=subject_id, status=status, dept=dept, db=db

        )

    return download_hod_substitutions_pdf(

        from_date=from_date, to_date=to_date, class_id=class_id,

        original_faculty_id=original_faculty_id, substitute_faculty_id=substitute_faculty_id,

        subject_id=subject_id, status=status, dept=dept, db=db

    )


def _goon_export_response(content: bytes, filename: str, fmt: str) -> RawResponse:
    media = (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        if fmt == "excel"
        else "application/pdf"
    )
    return RawResponse(
        content=content,
        media_type=media,
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Access-Control-Expose-Headers": "Content-Disposition",
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        },
    )


def _faculty_export_filename(report_type: str, ext: str, from_date: Optional[str], to_date: Optional[str]) -> str:
    yr = (to_date or from_date or get_ist_now().strftime("%Y"))[:4]
    prefix = "GOON_Faculty_Substitution" if report_type == "substitutions" else "GOON_Faculty_Attendance"
    return f"{prefix}_{yr}.{ext}"


def _student_export_filename(
    ext: str,
    period: Optional[str],
    below_75_only: bool,
    from_date: Optional[str],
    to_date: Optional[str],
) -> str:
    if below_75_only:
        return f"GOON_Students_Below_75_Percent.{ext}"
    p = (period or "today").strip().lower().replace(" ", "_")
    if p == "today":
        return f"GOON_Student_Attendance_Today.{ext}"
    if p in ("this_week", "week"):
        return f"GOON_Student_Attendance_This_Week.{ext}"
    if p in ("this_month", "month"):
        return f"GOON_Student_Attendance_This_Month.{ext}"
    f_lbl = (from_date or get_ist_now().strftime("%Y-%m-%d")).replace("-", "")
    t_lbl = (to_date or f_lbl).replace("-", "")
    return f"GOON_Student_Attendance_{f_lbl}_{t_lbl}.{ext}"


@router.get("/reports/faculty/preview")
def get_hod_faculty_advanced_preview(
    report_type: str = Query("attendance", description="attendance or substitutions"),
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    period: Optional[str] = None,
    faculty_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    academic_year: Optional[str] = None,
    class_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """Returns live JSON preview for Faculty Attendance Details or Faculty Substitution Details."""
    if report_type.strip().lower() == "substitutions":
        return build_hod_faculty_substitutions_dataset(
            db=db,
            department=dept,
            from_date=from_date,
            to_date=to_date,
            class_id=class_id,
            faculty_id=faculty_id,
            original_faculty_id=original_faculty_id,
            substitute_faculty_id=substitute_faculty_id,
            subject_id=subject_id,
            academic_year=academic_year,
            status=status,
        )
    return build_hod_faculty_attendance_dataset(
        db=db,
        department=dept,
        from_date=from_date,
        to_date=to_date,
        period=period,
        faculty_id=faculty_id,
        academic_year=academic_year,
        class_id=class_id,
        subject_id=subject_id,
        status=status,
    )


@router.get("/reports/faculty/excel")
def download_hod_faculty_advanced_excel(
    report_type: str = Query("attendance"),
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    period: Optional[str] = None,
    faculty_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    academic_year: Optional[str] = None,
    class_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    r_type = report_type.strip().lower()
    if r_type == "substitutions":
        content = export_hod_faculty_substitutions_excel(
            db=db,
            department=dept,
            from_date=from_date,
            to_date=to_date,
            class_id=class_id,
            faculty_id=faculty_id,
            original_faculty_id=original_faculty_id,
            substitute_faculty_id=substitute_faculty_id,
            subject_id=subject_id,
            academic_year=academic_year,
            status=status,
        )
    else:
        content = export_hod_faculty_attendance_excel(
            db=db,
            department=dept,
            from_date=from_date,
            to_date=to_date,
            period=period,
            faculty_id=faculty_id,
            academic_year=academic_year,
            class_id=class_id,
            subject_id=subject_id,
            status=status,
        )
    return _goon_export_response(content, _faculty_export_filename(r_type, "xlsx", from_date, to_date), "excel")


@router.get("/reports/faculty/pdf")
def download_hod_faculty_advanced_pdf(
    report_type: str = Query("attendance"),
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    period: Optional[str] = None,
    faculty_id: Optional[int] = None,
    original_faculty_id: Optional[int] = None,
    substitute_faculty_id: Optional[int] = None,
    academic_year: Optional[str] = None,
    class_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    status: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    r_type = report_type.strip().lower()
    if r_type == "substitutions":
        content = export_hod_faculty_substitutions_pdf(
            db=db,
            department=dept,
            from_date=from_date,
            to_date=to_date,
            class_id=class_id,
            faculty_id=faculty_id,
            original_faculty_id=original_faculty_id,
            substitute_faculty_id=substitute_faculty_id,
            subject_id=subject_id,
            academic_year=academic_year,
            status=status,
        )
    else:
        content = export_hod_faculty_attendance_pdf(
            db=db,
            department=dept,
            from_date=from_date,
            to_date=to_date,
            period=period,
            faculty_id=faculty_id,
            academic_year=academic_year,
            class_id=class_id,
            subject_id=subject_id,
            status=status,
        )
    return _goon_export_response(content, _faculty_export_filename(r_type, "pdf", from_date, to_date), "pdf")


@router.get("/reports/students/preview")
def get_hod_students_advanced_preview(
    period: Optional[str] = "today",
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    academic_year: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    semester: Optional[str] = None,
    section: Optional[str] = None,
    student_id: Optional[int] = None,
    status: Optional[str] = "All",
    below_75_only: bool = False,
    subject_id: Optional[int] = None,
    search: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """Returns live JSON preview for Student Details & Students Below 75% Attendance reports."""
    return build_hod_student_advanced_report(
        db=db,
        department=dept,
        period=period,
        from_date=from_date,
        to_date=to_date,
        academic_year=academic_year,
        year=year,
        class_id=class_id,
        semester=semester,
        section=section,
        student_id=student_id,
        status=status,
        below_75_only=below_75_only,
        subject_id=subject_id,
        search=search,
    )


@router.get("/reports/students/excel")
def download_hod_students_advanced_excel(
    period: Optional[str] = "today",
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    academic_year: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    semester: Optional[str] = None,
    section: Optional[str] = None,
    student_id: Optional[int] = None,
    status: Optional[str] = "All",
    below_75_only: bool = False,
    subject_id: Optional[int] = None,
    search: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    content = export_hod_student_advanced_excel(
        db=db,
        department=dept,
        period=period,
        from_date=from_date,
        to_date=to_date,
        academic_year=academic_year,
        year=year,
        class_id=class_id,
        semester=semester,
        section=section,
        student_id=student_id,
        status=status,
        below_75_only=below_75_only,
        subject_id=subject_id,
        search=search,
    )
    return _goon_export_response(
        content,
        _student_export_filename("xlsx", period, below_75_only, from_date, to_date),
        "excel",
    )


@router.get("/reports/students/pdf")
def download_hod_students_advanced_pdf(
    period: Optional[str] = "today",
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    academic_year: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    semester: Optional[str] = None,
    section: Optional[str] = None,
    student_id: Optional[int] = None,
    status: Optional[str] = "All",
    below_75_only: bool = False,
    subject_id: Optional[int] = None,
    search: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    content = export_hod_student_advanced_pdf(
        db=db,
        department=dept,
        period=period,
        from_date=from_date,
        to_date=to_date,
        academic_year=academic_year,
        year=year,
        class_id=class_id,
        semester=semester,
        section=section,
        student_id=student_id,
        status=status,
        below_75_only=below_75_only,
        subject_id=subject_id,
        search=search,
    )
    return _goon_export_response(
        content,
        _student_export_filename("pdf", period, below_75_only, from_date, to_date),
        "pdf",
    )


@router.get("/reports/students/today-absentees")
def get_hod_reports_today_absentees(
    academic_year: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    semester: Optional[str] = None,
    section: Optional[str] = None,
    student_id: Optional[int] = None,
    subject_id: Optional[int] = None,
    search: Optional[str] = None,
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """
    Authoritative Today's Absentees & Session Submission Verification endpoint
    for Department Reports -> Student Details -> Shortage (<75%) dropdown.
    """
    return build_hod_today_absentees_status_report(
        db=db,
        department=dept,
        academic_year=academic_year,
        year=year,
        class_id=class_id,
        semester=semester,
        section=section,
        student_id=student_id,
        subject_id=subject_id,
        search=search,
    )



# Module 8 — Department Notifications



# ─────────────────────────────────────────────────────────────────────────────







def _to_utc_iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    return (dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)).isoformat()


@router.get("/notifications")
def get_hod_notifications(
    unread_only: bool = False,
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(require_hod_or_admin),
    db: Session = Depends(get_db),
):
    safe_limit = max(1, min(limit, 100))
    safe_skip = max(0, skip)
    notifs = NotificationService.get_user_notification_history(
        db=db,
        user_id=current_user.id,
        skip=safe_skip,
        limit=safe_limit,
        unread_only=unread_only,
    )
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)

    return {
        "unread_count": counts["unread_count"],
        "total_count": counts["total_count"],
        "read_count": counts["read_count"],
        "items": [{
            "id": n.id,
            "title": n.title,
            "body": n.body,
            "channel_id": n.channel_id,
            "is_read": bool(n.is_read) if n.is_read is not None else False,
            "data_payload": n.data_payload,
            "notification_type": n.notification_type,
            "is_pinned": bool(getattr(n, "is_pinned", False) or False),
            "created_at": _to_utc_iso(n.created_at),
        } for n in notifs],
    }


@router.post("/notifications/{notif_id}/read")
def mark_hod_notification_read(
    notif_id: int,
    current_user: User = Depends(require_hod_or_admin),
    db: Session = Depends(get_db),
):
    success = NotificationService.mark_notification_as_read(db=db, log_id=notif_id, user_id=current_user.id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found or access denied.")
    sync_bus.publish(entity="notifications", action="READ", entity_id=notif_id, user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    return {"success": True, "id": notif_id, **counts}


@router.post("/notifications/read-all")
def mark_all_hod_notifications_read(
    current_user: User = Depends(require_hod_or_admin),
    db: Session = Depends(get_db),
):
    marked_count = NotificationService.mark_all_notifications_as_read(db=db, user_id=current_user.id)
    sync_bus.publish(entity="notifications", action="READ_ALL", user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    return {"success": True, "count": marked_count, **counts}


@router.delete("/notifications/{notif_id}")
@router.post("/notifications/{notif_id}/delete")
def delete_hod_notification(
    notif_id: int,
    current_user: User = Depends(require_hod_or_admin),
    db: Session = Depends(get_db),
):
    """
    Soft-deletes an individual notification belonging to the authenticated HOD user.
    Reuses NotificationService.soft_delete_notification to ensure recipient-only
    deletion and pinned-notification protection.
    """
    log = (
        db.query(NotificationLog)
        .filter(
            NotificationLog.id == notif_id,
            NotificationLog.user_id == current_user.id,
            NotificationService._active_filter(),
        )
        .first()
    )
    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found or access denied",
        )
    if getattr(log, "is_pinned", False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Pinned notifications cannot be deleted. Please unpin before deleting.",
        )

    success = NotificationService.soft_delete_notification(
        db=db, log_id=notif_id, user_id=current_user.id
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to delete notification or notification is pinned",
        )

    sync_bus.publish(entity="notifications", action="DELETE", entity_id=notif_id, user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    return {
        "success": True,
        "id": notif_id,
        **counts,
        "message": "Notification deleted successfully",
    }











# ─────────────────────────────────────────────────────────────────────────────



# Module 9 — Support & Helpdesk: HOD to Super Admin (Critical)



# ─────────────────────────────────────────────────────────────────────────────







@router.post("/support/tickets")

@router.post("/support-tickets", include_in_schema=False)



async def create_support_ticket(



    request: Request,



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    content_type = request.headers.get("content-type", "")



    attachment = None



    if "application/json" in content_type:



        body_data = await request.json()



        title = str(body_data.get("title", ""))



        description = str(body_data.get("description", ""))



        category = str(body_data.get("category", "General Query"))



        priority = str(body_data.get("priority", "NORMAL"))



    else:



        form = await request.form()



        title = str(form.get("title", ""))



        description = str(form.get("description", ""))



        category = str(form.get("category", "General Query"))



        priority = str(form.get("priority", "NORMAL"))



        attachment = form.get("attachment")







    if not title.strip() or not description.strip():



        raise HTTPException(status_code=400, detail="Title and description cannot be empty.")







    clean_prio = priority.upper()



    if clean_prio not in ["LOW", "NORMAL", "HIGH", "URGENT"]:



        clean_prio = "NORMAL"







    ticket_num = _generate_ticket_number(db)







    # Handle optional attachment



    attachment_path = None



    attachment_name = None



    if attachment and attachment.filename:



        # Validate file size <= 10MB



        attachment.file.seek(0, 2)



        size = attachment.file.tell()



        attachment.file.seek(0)



        if size > 10 * 1024 * 1024:



            raise HTTPException(status_code=400, detail="Attachment size cannot exceed 10MB.")







        upload_dir = os.path.join("uploads", "support_tickets")



        os.makedirs(upload_dir, exist_ok=True)



        ext = os.path.splitext(attachment.filename)[1].lower()



        if ext not in [".jpg", ".jpeg", ".png", ".pdf", ".txt", ".csv"]:



            raise HTTPException(status_code=400, detail="Unsupported attachment type. Allowed: JPG, PNG, PDF, TXT, CSV.")







        safe_filename = f"{uuid.uuid4().hex}{ext}"



        target_path = os.path.join(upload_dir, safe_filename)



        with open(target_path, "wb") as f_out:



            shutil.copyfileobj(attachment.file, f_out)



        attachment_path = target_path



        attachment_name = attachment.filename







    ticket = SupportTicket(



        ticket_number=ticket_num,



        title=title.strip(),



        description=description.strip(),



        category=category,



        priority=TicketPriority(clean_prio),



        status=TicketStatus.NEW,



        department=dept,



        created_by_user_id=current_user.id,



        attachment_path=attachment_path,



        attachment_name=attachment_name,



        created_at=datetime.now(timezone.utc),



        updated_at=datetime.now(timezone.utc),



    )



    db.add(ticket)



    db.flush()







    # Initial message in conversation



    first_msg = TicketMessage(



        ticket_id=ticket.id,



        sender_user_id=current_user.id,



        sender_role="HOD",



        message=description.strip(),



        attachment_path=attachment_path,



        attachment_name=attachment_name,



        is_read=False,



        read_at=None,



        created_at=datetime.now(timezone.utc),



    )



    db.add(first_msg)







    _add_audit(



        db, current_user.id, "CREATE_TICKET",



        f"Created support ticket {ticket.ticket_number} ('{ticket.title}') in category '{category}'",



        target=ticket.ticket_number



    )







    # Notify Super Admin(s)



    admins = db.query(User).filter(User.role == UserRole.ADMIN, User.is_active == True).all()



    for admin in admins:



        _notify_user(



            db, admin.id,



            f"New Support Ticket: {ticket.ticket_number}",



            f"[{dept} HOD] {ticket.title} (Priority: {clean_prio})",



            channel="GO_ON_ADMIN"



        )







    db.commit()



    db.refresh(ticket)
    sync_bus.publish(entity="support_tickets", action="CREATE", entity_id=ticket.id, department=dept, user_id=current_user.id)







    return {



        "message": "Support ticket created successfully.",



        "ticket": {



            "id": ticket.id,



            "ticket_number": ticket.ticket_number,



            "title": ticket.title,



            "category": ticket.category,



            "priority": ticket.priority.value if hasattr(ticket.priority, "value") else str(ticket.priority),



            "status": ticket.status.value if hasattr(ticket.status, "value") else str(ticket.status),



            "created_at": ticket.created_at.isoformat(),



        }



    }











@router.get("/support/tickets")

@router.get("/support-tickets", include_in_schema=False)



def get_hod_support_tickets(



    status: Optional[str] = None,



    priority: Optional[str] = None,



    category: Optional[str] = None,



    search: Optional[str] = None,



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    query = (



        db.query(SupportTicket)



        .filter(SupportTicket.department == dept, SupportTicket.created_by_user_id == current_user.id)



    )







    if status:



        query = query.filter(SupportTicket.status == status.upper())



    if priority:



        query = query.filter(SupportTicket.priority == priority.upper())



    if category:



        query = query.filter(SupportTicket.category == category)



    if search:



        search_term = f"%{search.strip().lower()}%"



        query = query.filter(



            or_(



                func.lower(SupportTicket.title).like(search_term),



                func.lower(SupportTicket.ticket_number).like(search_term),



                func.lower(SupportTicket.description).like(search_term)



            )



        )







    tickets = query.order_by(SupportTicket.updated_at.desc()).all()







    items = []



    for t in tickets:



        # Check unread replies from ADMIN



        unread_replies = (



            db.query(TicketMessage)



            .filter(



                TicketMessage.ticket_id == t.id,



                TicketMessage.sender_role == "ADMIN",



                TicketMessage.is_read == False



            )



            .count()



        )







        last_msg = (



            db.query(TicketMessage)



            .filter(TicketMessage.ticket_id == t.id)



            .order_by(TicketMessage.created_at.desc())



            .first()



        )







        items.append({



            "id": t.id,



            "ticket_number": t.ticket_number,



            "title": t.title,



            "category": t.category,



            "priority": t.priority.value if hasattr(t.priority, "value") else str(t.priority),



            "status": t.status.value if hasattr(t.status, "value") else str(t.status),



            "created_at": t.created_at.isoformat() if t.created_at else None,



            "updated_at": t.updated_at.isoformat() if t.updated_at else None,



            "unread_replies": unread_replies,



            "last_message_at": last_msg.created_at.isoformat() if last_msg else None,



            "last_sender_role": last_msg.sender_role if last_msg else None,



        })







    return items











@router.get("/support/tickets/{ticket_id}")

@router.get("/support-tickets/{ticket_id}", include_in_schema=False)



def get_hod_support_ticket_detail(



    ticket_id: int,



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    ticket = (



        db.query(SupportTicket)



        .filter(



            SupportTicket.id == ticket_id,



            SupportTicket.department == dept,



            SupportTicket.created_by_user_id == current_user.id



        )



        .first()



    )



    if not ticket:



        raise HTTPException(status_code=404, detail="Support ticket not found.")







    # Mark all unread ADMIN messages as read



    db.query(TicketMessage).filter(



        TicketMessage.ticket_id == ticket.id,



        TicketMessage.sender_role == "ADMIN",



        TicketMessage.is_read == False



    ).update({



        TicketMessage.is_read: True,



        TicketMessage.read_at: datetime.now(timezone.utc)



    })



    db.commit()







    messages = (



        db.query(TicketMessage)



        .filter(TicketMessage.ticket_id == ticket.id)



        .order_by(TicketMessage.created_at.asc())



        .all()



    )







    return {



        "id": ticket.id,



        "ticket_number": ticket.ticket_number,



        "title": ticket.title,



        "description": ticket.description,



        "category": ticket.category,



        "priority": ticket.priority.value if hasattr(ticket.priority, "value") else str(ticket.priority),



        "status": ticket.status.value if hasattr(ticket.status, "value") else str(ticket.status),



        "department": ticket.department,



        "attachment_name": ticket.attachment_name,



        "created_at": ticket.created_at.isoformat() if ticket.created_at else None,



        "updated_at": ticket.updated_at.isoformat() if ticket.updated_at else None,



        "resolved_at": ticket.resolved_at.isoformat() if ticket.resolved_at else None,



        "messages": [{



            "id": m.id,



            "sender_role": m.sender_role,



            "sender_name": m.sender.username if m.sender else m.sender_role,



            "message": m.message,



            "attachment_name": m.attachment_name,



            "is_read": m.is_read,



            "created_at": m.created_at.isoformat() if m.created_at else None,



        } for m in messages]



    }











class TicketReplyRequest(BaseModel):



    message: str











@router.post("/support/tickets/{ticket_id}/reply")

@router.post("/support-tickets/{ticket_id}/reply", include_in_schema=False)



def reply_support_ticket(



    ticket_id: int,



    data: TicketReplyRequest,



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    ticket = (



        db.query(SupportTicket)



        .filter(



            SupportTicket.id == ticket_id,



            SupportTicket.department == dept,



            SupportTicket.created_by_user_id == current_user.id



        )



        .first()



    )



    if not ticket:



        raise HTTPException(status_code=404, detail="Support ticket not found.")







    if ticket.status == TicketStatus.CLOSED:



        raise HTTPException(status_code=400, detail="Cannot reply to a closed ticket. Please raise a new ticket.")







    clean_msg = data.message.strip()



    if not clean_msg:



        raise HTTPException(status_code=400, detail="Reply message cannot be empty.")







    msg = TicketMessage(



        ticket_id=ticket.id,



        sender_user_id=current_user.id,



        sender_role="HOD",



        message=clean_msg,



        is_read=False,



        read_at=None,



        created_at=datetime.now(timezone.utc),



    )



    db.add(msg)







    # State transition: if waiting for HOD, move back to IN_PROGRESS or OPEN



    if ticket.status == TicketStatus.WAITING_FOR_HOD:



        ticket.status = TicketStatus.IN_PROGRESS



    ticket.updated_at = datetime.now(timezone.utc)







    _add_audit(



        db, current_user.id, "REPLY_TICKET",



        f"HOD replied to support ticket {ticket.ticket_number}",



        target=ticket.ticket_number



    )







    # Notify assigned admin or all admins



    admins = db.query(User).filter(User.role == UserRole.ADMIN, User.is_active == True).all()



    for admin in admins:



        _notify_user(



            db, admin.id,



            f"Reply on Ticket: {ticket.ticket_number}",



            f"[{dept} HOD] {clean_msg[:120]}...",



            channel="GO_ON_ADMIN"



        )







    db.commit()
    sync_bus.publish(entity="support_tickets", action="REPLY", entity_id=ticket.id, department=dept, user_id=current_user.id)







    return {"message": "Reply sent successfully.", "message_id": msg.id}











# ─────────────────────────────────────────────────────────────────────────────



# Module 10 — Activity & Audit Trail



# ─────────────────────────────────────────────────────────────────────────────







@router.get("/audit-logs")



def get_hod_audit_logs(



    page: int = Query(1, ge=1),



    page_size: int = Query(25, ge=1, le=100),



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    query = (



        db.query(AuditLog)



        .filter(AuditLog.user_id == current_user.id)



        .order_by(AuditLog.timestamp.desc(), AuditLog.id.desc())



    )







    total = query.count()



    start_idx = (page - 1) * page_size



    logs = query.offset(start_idx).limit(page_size).all()







    return {



        "total": total,



        "page": page,



        "page_size": page_size,



        "items": [{



            "id": l.id,



            "action": l.action,



            "target": l.target,



            "details": l.details,



            "timestamp": l.timestamp.isoformat() if l.timestamp else None,



        } for l in logs]



    }











# ─────────────────────────────────────────────────────────────────────────────



# Module 11 — My Preferences



# ─────────────────────────────────────────────────────────────────────────────







@router.get("/preferences")



def get_hod_preferences(



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



):



    return {



        "department": dept,



        "notifications_enabled": True,



        "daily_summary_digest": True,



        "shortage_alerts_enabled": True,



    }











class UpdatePreferencesRequest(BaseModel):



    notifications_enabled: Optional[bool] = None



    daily_summary_digest: Optional[bool] = None



    shortage_alerts_enabled: Optional[bool] = None











@router.put("/preferences")



def update_hod_preferences(



    data: UpdatePreferencesRequest,



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



):
    sync_bus.publish(entity="policies", action="HOD_PREFERENCES_UPDATE", department=dept, user_id=current_user.id)



    return {"message": "Preferences updated successfully."}



























# ─────────────────────────────────────────────────────────────────────────────



# Module 12: HOD Profile & Account Self-Service



# ─────────────────────────────────────────────────────────────────────────────







@router.get("/profile")



def get_hod_profile(



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    from app.core.avatars import resolve_faculty_avatar







    fac = current_user.faculty_profile



    full_name = fac.full_name if fac else current_user.username



    employee_id = fac.employee_id if fac else current_user.login_identifier or current_user.username



    phone = fac.phone if fac else None



    avatar_id = (fac.avatar_id if fac else None) or current_user.avatar_id







    return {



        "success": True,



        "user_id": current_user.id,



        "username": current_user.username,



        "employee_id": employee_id,



        "full_name": full_name,



        "email": current_user.email or "",



        "phone": phone or "",



        "department": dept,



        "institution": "Main Campus",



        "role": current_user.role.value,



        "is_active": current_user.is_active,



        "avatar_id": resolve_faculty_avatar(avatar_id, current_user.username),



        "created_at": current_user.created_at.isoformat() if current_user.created_at else None,



        "message": "HOD profile retrieved successfully",



    }











@router.patch("/profile")



@router.put("/profile")



def update_hod_profile(



    body: Dict[str, Any],



    current_user: User = Depends(require_hod_or_admin),



    dept: str = Depends(get_current_hod_department_or_admin),



    db: Session = Depends(get_db)



):



    import re



    from app.core.avatars import is_valid_faculty_avatar







    fac = current_user.faculty_profile







    # 1. Full name validation & update



    if "full_name" in body and body["full_name"] is not None:



        name_str = str(body["full_name"]).strip()



        if len(name_str) < 2:



            raise HTTPException(status_code=400, detail="Full name must be at least 2 characters.")



        if len(name_str) > 100:



            raise HTTPException(status_code=400, detail="Full name must not exceed 100 characters.")



        if fac:



            fac.full_name = name_str







    # 2. Email validation & update



    if "email" in body and body["email"] is not None:



        raw_email = str(body["email"]).strip()



        if raw_email:



            email_pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"



            if not re.match(email_pattern, raw_email):



                raise HTTPException(status_code=400, detail="Invalid email format.")



            existing = db.query(User).filter(func.lower(User.email) == raw_email.lower(), User.id != current_user.id).first()



            if existing:



                raise HTTPException(status_code=400, detail="Email is already in use by another account.")



            current_user.email = raw_email



        else:



            current_user.email = None







    # 3. Phone validation & update



    if "phone" in body and body["phone"] is not None:



        raw_phone = str(body["phone"]).strip()



        if raw_phone:



            cleaned_phone = re.sub(r"[\s\-\(\)\+]", "", raw_phone)



            if not (10 <= len(cleaned_phone) <= 15) or not cleaned_phone.isdigit():



                raise HTTPException(status_code=400, detail="Phone number must be between 10 and 15 digits.")



            if fac:



                fac.phone = raw_phone



        else:



            if fac:



                fac.phone = None







    # 4. Avatar validation & update



    if "avatar_id" in body:



        new_av = str(body["avatar_id"]).strip() if body["avatar_id"] else None



        if new_av:



            if not is_valid_faculty_avatar(new_av):



                raise HTTPException(status_code=400, detail=f"Invalid avatar ID '{new_av}'.")



            if fac:



                fac.avatar_id = new_av



            current_user.avatar_id = new_av



        else:



            if fac:



                fac.avatar_id = None



            current_user.avatar_id = None







    _add_audit(



        db, current_user.id, "UPDATE_HOD_PROFILE",



        f"HOD {current_user.username} updated profile contact details",



        target=f"User #{current_user.id}"



    )







    db.commit()







    return get_hod_profile(current_user=current_user, dept=dept, db=db)





# ─────────────────────────────────────────────────────────────────────────────
# Module: HOD Department Messaging, Announcement Forwarding & Notifications
# ─────────────────────────────────────────────────────────────────────────────

class DepartmentMessageCreateIn(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    content: str = Field(..., min_length=3)
    priority: str = Field("NORMAL")  # NORMAL, IMPORTANT, URGENT
    target_audience: str = Field("ALL")  # ALL, FACULTY, STUDENTS
    target_class_id: Optional[int] = None


class DepartmentMessageForwardIn(BaseModel):
    announcement_id: int
    target_audience: str = Field("ALL")  # ALL, FACULTY, STUDENTS
    target_class_id: Optional[int] = None
    forwarding_note: Optional[str] = None
    priority: Optional[str] = None


@router.get("/messages/recipients-preview")
def get_recipients_preview(
    target_audience: str = Query("ALL"),
    target_class_id: Optional[int] = Query(None),
    current_user: User = Depends(require_hod_or_admin),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """
    Returns live recipient counts (Faculty, Students, Total) strictly scoped to the
    authenticated HOD's authorized department and optional target class.
    """
    target_audience = target_audience.strip().upper()
    if target_audience not in ("ALL", "FACULTY", "STUDENTS"):
        target_audience = "ALL"

    class_name = None
    if target_class_id:
        cs = (
            db.query(ClassSection)
            .join(Student, Student.class_id == ClassSection.id)
            .filter(
                ClassSection.id == target_class_id,
                Student.department == dept,
                Student.is_deleted == False,
            )
            .first()
        )
        if not cs:
            raise HTTPException(
                status_code=400,
                detail=f"Selected class (ID {target_class_id}) is not authorized for {dept}.",
            )
        class_name = cs.name

    # Calculate faculty count
    f_count = 0
    if target_audience in ("FACULTY", "ALL"):
        if target_class_id:
            assignments = (
                db.query(FacultyAssignment)
                .filter(FacultyAssignment.class_id == target_class_id)
                .all()
            )
            f_ids = set()
            for a in assignments:
                if a.faculty and a.faculty.department == dept and a.faculty.user_id and a.faculty.user and a.faculty.user.is_active:
                    f_ids.add(a.faculty.user_id)
                for af in a.authorized_faculty:
                    if af.department == dept and af.user_id and af.user and af.user.is_active:
                        f_ids.add(af.user_id)
            f_ids.discard(current_user.id)
            f_count = len(f_ids)
        else:
            faculty_list = (
                db.query(Faculty)
                .join(User, Faculty.user_id == User.id)
                .filter(
                    Faculty.department == dept,
                    Faculty.is_deleted == False,
                    Faculty.user_id.isnot(None),
                    User.is_active == True,
                    User.is_deleted == False,
                    User.id != current_user.id,
                )
                .all()
            )
            f_count = len(faculty_list)

    # Calculate student count
    s_count = 0
    if target_audience in ("STUDENTS", "ALL"):
        sq = (
            db.query(Student)
            .join(User, Student.user_id == User.id)
            .filter(
                Student.department == dept,
                Student.user_id.isnot(None),
                User.is_active == True,
                User.is_deleted == False,
                Student.is_deleted == False,
            )
        )
        if target_class_id:
            sq = sq.filter(Student.class_id == target_class_id)
        s_count = sq.count()

    total_count = f_count + s_count
    return {
        "faculty_count": f_count,
        "student_count": s_count,
        "total_count": total_count,
        "department": dept,
        "target_audience": target_audience,
        "target_class_id": target_class_id,
        "class_name": class_name,
    }


@router.get("/messages")
def get_department_messages(
    current_user: User = Depends(require_hod_or_admin),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """
    Returns chronological list of Department Messages and Forwarded Announcements
    sent by this HOD, strictly scoped to their department.
    """
    messages = (
        db.query(DepartmentAnnouncement)
        .filter(DepartmentAnnouncement.department == dept)
        .order_by(DepartmentAnnouncement.created_at.desc())
        .limit(50)
        .all()
    )

    results = []
    for m in messages:
        c_name = m.target_class.name if m.target_class else None
        results.append({
            "id": m.id,
            "department": m.department,
            "title": m.title,
            "content": m.content,
            "priority": m.priority,
            "target_audience": m.target_audience,
            "target_class_id": m.target_class_id,
            "target_class_name": c_name,
            "is_forwarded": m.is_forwarded,
            "original_announcement_id": m.original_announcement_id,
            "original_sender_name": m.original_sender_name,
            "original_sender_role": m.original_sender_role,
            "original_title": m.original_title,
            "original_content": m.original_content,
            "original_created_at": _to_utc_iso(m.original_created_at),
            "forwarding_note": m.forwarding_note,
            "recipients_count": m.recipients_count,
            "created_at": _to_utc_iso(m.created_at),
        })
    return results


@router.post("/messages")
def create_department_message(
    payload: DepartmentMessageCreateIn,
    current_user: User = Depends(require_hod_or_admin),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """
    Composes and publishes a new Department Message to faculty, students, or both,
    strictly scoped to the HOD's authorized department.
    """
    title = payload.title.strip()
    content = payload.content.strip()
    priority = payload.priority.strip().upper()
    if priority not in ("NORMAL", "IMPORTANT", "URGENT"):
        priority = "NORMAL"

    target_audience = payload.target_audience.strip().upper()
    if target_audience not in ("ALL", "FACULTY", "STUDENTS"):
        target_audience = "ALL"

    # Validate target class if specified
    if payload.target_class_id:
        cs = (
            db.query(ClassSection)
            .join(Student, Student.class_id == ClassSection.id)
            .filter(
                ClassSection.id == payload.target_class_id,
                Student.department == dept,
                Student.is_deleted == False,
            )
            .first()
        )
        if not cs:
            raise HTTPException(
                status_code=400,
                detail=f"Selected class (ID {payload.target_class_id}) is not authorized for {dept}.",
            )

    # Duplicate prevention (within last 5 seconds)
    recent_cutoff = datetime.now(timezone.utc) - timedelta(seconds=5)
    dup = (
        db.query(DepartmentAnnouncement)
        .filter(
            DepartmentAnnouncement.department == dept,
            DepartmentAnnouncement.sender_user_id == current_user.id,
            DepartmentAnnouncement.title == title,
            DepartmentAnnouncement.target_audience == target_audience,
            DepartmentAnnouncement.created_at >= recent_cutoff,
        )
        .first()
    )
    if dup:
        return {
            "success": True,
            "already_exists": True,
            "message": "Duplicate submission detected. Message already sent.",
            "id": dup.id,
            "recipients_count": dup.recipients_count,
        }

    dept_msg = DepartmentAnnouncement(
        department=dept,
        sender_user_id=current_user.id,
        title=title,
        content=content,
        priority=priority,
        target_audience=target_audience,
        target_class_id=payload.target_class_id,
        is_forwarded=False,
    )
    db.add(dept_msg)
    db.commit()
    db.refresh(dept_msg)

    dispatch_res = NotificationService.dispatch_department_message(
        db=db,
        dept_msg=dept_msg,
        sender_user=current_user,
    )
    sync_bus.publish(entity="announcements", action="HOD_MESSAGE_CREATE", entity_id=dept_msg.id, department=dept)
    sync_bus.publish(entity="notifications", action="DEPARTMENT_MESSAGE", entity_id=dept_msg.id, department=dept)

    return {
        "success": True,
        "message": "Department message dispatched successfully.",
        "id": dept_msg.id,
        "title": dept_msg.title,
        "department": dept,
        "priority": dept_msg.priority,
        "target_audience": dept_msg.target_audience,
        "recipients_count": dispatch_res.get("recipients_count", 0),
        "devices_targeted": dispatch_res.get("devices_targeted", 0),
        "devices_sent": dispatch_res.get("devices_sent", 0),
    }


@router.get("/messages/forwardable")
def get_forwardable_announcements(
    current_user: User = Depends(require_hod_or_admin),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """
    Returns active CollegeAnnouncements from Principal or Super Admin
    eligible to be forwarded to department faculty/students.
    """
    announcements = (
        db.query(CollegeAnnouncement)
        .filter(CollegeAnnouncement.is_active == True)
        .order_by(CollegeAnnouncement.created_at.desc())
        .limit(50)
        .all()
    )

    results = []
    for a in announcements:
        creator_name = (
            a.creator.full_name
            if (a.creator and getattr(a.creator, "full_name", None))
            else (a.creator.username if a.creator else "Institution Admin")
        )
        creator_role = (
            a.creator.role.value
            if (a.creator and hasattr(a.creator.role, "value"))
            else (str(a.creator.role) if a.creator else "ADMIN")
        )
        priority_val = a.priority.value if hasattr(a.priority, "value") else str(a.priority or "NORMAL")
        results.append({
            "id": a.id,
            "title": a.title,
            "content": a.content,
            "priority": priority_val,
            "target_audience": a.target_audience,
            "institution": a.institution,
            "creator_name": creator_name,
            "creator_role": creator_role,
            "created_at": _to_utc_iso(a.created_at),
        })
    return results


@router.post("/messages/forward")
def forward_college_announcement(
    payload: DepartmentMessageForwardIn,
    current_user: User = Depends(require_hod_or_admin),
    dept: str = Depends(get_current_hod_department_or_admin),
    db: Session = Depends(get_db),
):
    """
    Forwards an active CollegeAnnouncement to department recipients with an optional forwarding note.
    """
    orig = (
        db.query(CollegeAnnouncement)
        .filter(CollegeAnnouncement.id == payload.announcement_id, CollegeAnnouncement.is_active == True)
        .first()
    )
    if not orig:
        raise HTTPException(
            status_code=404,
            detail=f"Announcement #{payload.announcement_id} not found or inactive.",
        )

    target_audience = payload.target_audience.strip().upper()
    if target_audience not in ("ALL", "FACULTY", "STUDENTS"):
        target_audience = "ALL"

    # Validate target class if provided
    if payload.target_class_id:
        cs = (
            db.query(ClassSection)
            .join(Student, Student.class_id == ClassSection.id)
            .filter(
                ClassSection.id == payload.target_class_id,
                Student.department == dept,
                Student.is_deleted == False,
            )
            .first()
        )
        if not cs:
            raise HTTPException(
                status_code=400,
                detail=f"Selected class (ID {payload.target_class_id}) is not authorized for {dept}.",
            )

    # Priority
    priority = (
        payload.priority.strip().upper()
        if payload.priority
        else (orig.priority.value if hasattr(orig.priority, "value") else str(orig.priority or "NORMAL"))
    )
    if priority not in ("NORMAL", "IMPORTANT", "URGENT"):
        priority = "NORMAL"

    forwarding_note = payload.forwarding_note.strip() if payload.forwarding_note else None

    # Duplicate prevention
    recent_cutoff = datetime.now(timezone.utc) - timedelta(seconds=5)
    dup = (
        db.query(DepartmentAnnouncement)
        .filter(
            DepartmentAnnouncement.department == dept,
            DepartmentAnnouncement.sender_user_id == current_user.id,
            DepartmentAnnouncement.original_announcement_id == orig.id,
            DepartmentAnnouncement.target_audience == target_audience,
            DepartmentAnnouncement.created_at >= recent_cutoff,
        )
        .first()
    )
    if dup:
        return {
            "success": True,
            "already_exists": True,
            "message": "Duplicate submission detected. Announcement already forwarded.",
            "id": dup.id,
            "recipients_count": dup.recipients_count,
        }

    orig_creator_name = (
        orig.creator.full_name
        if (orig.creator and getattr(orig.creator, "full_name", None))
        else (orig.creator.username if orig.creator else "Institution Admin")
    )
    orig_creator_role = (
        orig.creator.role.value
        if (orig.creator and hasattr(orig.creator.role, "value"))
        else (str(orig.creator.role) if orig.creator else "ADMIN")
    )

    fwd_title = f"[Fwd] {orig.title}"
    if forwarding_note:
        fwd_content = f"HOD Note: {forwarding_note}\n\n---\n{orig.content}"
    else:
        fwd_content = orig.content

    dept_msg = DepartmentAnnouncement(
        department=dept,
        sender_user_id=current_user.id,
        title=fwd_title,
        content=fwd_content,
        priority=priority,
        target_audience=target_audience,
        target_class_id=payload.target_class_id,
        is_forwarded=True,
        original_announcement_id=orig.id,
        original_sender_name=orig_creator_name,
        original_sender_role=orig_creator_role,
        original_title=orig.title,
        original_content=orig.content,
        original_created_at=orig.created_at,
        forwarding_note=forwarding_note,
    )
    db.add(dept_msg)
    db.commit()
    db.refresh(dept_msg)

    dispatch_res = NotificationService.dispatch_department_message(
        db=db,
        dept_msg=dept_msg,
        sender_user=current_user,
    )
    sync_bus.publish(entity="announcements", action="HOD_MESSAGE_CREATE", entity_id=dept_msg.id, department=dept)
    sync_bus.publish(entity="notifications", action="DEPARTMENT_MESSAGE", entity_id=dept_msg.id, department=dept)

    return {
        "success": True,
        "message": "Announcement forwarded to department successfully.",
        "id": dept_msg.id,
        "title": dept_msg.title,
        "department": dept,
        "priority": dept_msg.priority,
        "target_audience": dept_msg.target_audience,
        "recipients_count": dispatch_res.get("recipients_count", 0),
        "devices_targeted": dispatch_res.get("devices_targeted", 0),
        "devices_sent": dispatch_res.get("devices_sent", 0),
    }
