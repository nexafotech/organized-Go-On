from __future__ import annotations
import io
"""
Principal Admin Dashboard API.
Provides 10 dedicated institutional modules:
1. College Dashboard
2. Department Oversight
3. Attendance & Academic Monitoring
4. Approvals & Requests
5. Reports & Exports
6. Communication & Issues
7. Support & Helpdesk
8. Notifications
9. Activity & Audit Trail
10. My Preferences
"""
import os
import shutil
import secrets
from datetime import date as date_type, datetime, timezone, date, timedelta
from typing import List, Optional, Dict, Any

from fastapi import APIRouter, Request, Depends, HTTPException, status, Query, UploadFile, File, Form, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, and_, desc

from app.core.database import get_db
from app.services.sync_bus import sync_bus
from app.core.config import settings
from app.api.deps import (
    require_principal, get_current_principal_institution,
    require_principal_or_admin, get_current_principal_institution_or_admin
)
from app.models.user import User, Faculty, UserRole
from app.models.student import Student
from app.models.academic import ClassSection, Subject, Period, TimetableEntry, FacultyAssignment
from app.engines.policy_engine import AttendancePolicyEngine, get_active_policy, _status_counts, _safe_percentage
from app.engines.timetable_engine import get_ist_now
from app.models.attendance import ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus
from app.models.audit import AuditLog
from app.models.notification import NotificationLog
from app.schemas.notification import serialize_utc_iso
from app.services.notification_service import NotificationService
from app.models.hod import (
    SupportTicket, TicketCategory, TicketPriority, TicketStatus, TicketMessage,
    FacultySubstitution, SubstitutionStatus
)
from app.models.principal import (
    CollegeAnnouncement, AnnouncementPriority,
    PrincipalPreference
)
from app.services.principal_export_service import (
    export_college_attendance_excel, export_college_attendance_pdf,
    export_department_performance_excel, export_department_performance_pdf,
    build_custom_attendance_dataset, export_custom_attendance_excel, export_custom_attendance_pdf
)

router = APIRouter(prefix="/principal", tags=["Principal Dashboard"], dependencies=[Depends(require_principal_or_admin)])

ATTACHMENT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "uploads", "support_tickets"))
os.makedirs(ATTACHMENT_DIR, exist_ok=True)


def _add_audit(db: Session, actor_user_id: int, action: str, details: str, target: Optional[str] = None):
    log = AuditLog(user_id=actor_user_id, action=action, target=target, details=details)
    db.add(log)


def _notify_user(db: Session, user_id: int, title: str, body: str, channel: str = "GO_ON_ADMIN", route: Optional[str] = "notifications"):
    from app.services.notification_service import NotificationService
    safe_channel = "GO_ON_ADMIN" if channel == "GO_ON_PRINCIPAL" else channel
    NotificationService.notify_system_user(
        db=db,
        user_id=user_id,
        title=title,
        body=body,
        notif_type="SYSTEM",
        channel=safe_channel,
        route=route,
        flush_only=True,
    )


def _notify_super_admins(db: Session, title: str, body: str):
    admins = db.query(User).filter(User.role == UserRole.ADMIN, User.is_active == True).all()
    for adm in admins:
        _notify_user(db, adm.id, title, body, channel="GO_ON_ADMIN")


def _generate_ticket_number(db: Session, prefix: str = "PRIN") -> str:
    year = datetime.now(timezone.utc).year
    like_pattern = f"{prefix}-{year}-%"
    last = (
        db.query(SupportTicket.ticket_number)
        .filter(SupportTicket.ticket_number.like(like_pattern))
        .order_by(SupportTicket.id.desc())
        .first()
    )
    if last and last[0]:
        try:
            parts = last[0].split("-")
            seq = int(parts[-1]) + 1
        except Exception:
            seq = secrets.randbelow(89999) + 10000
    else:
        seq = 1
    return f"{prefix}-{year}-{seq:05d}"


# ─────────────────────────────────────────────────────────────────────────────
# Module 1: College Dashboard
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/dashboard")
def get_principal_dashboard(
    date_str: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    today_str = date_str if (isinstance(date_str, str) and date_str.strip()) else get_ist_now().strftime("%Y-%m-%d")

    total_students = db.query(Student).filter(Student.is_deleted == False).count()
    total_faculty = (
        db.query(Faculty)
        .join(User, Faculty.user_id == User.id)
        .filter(
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
            User.role.in_([UserRole.FACULTY, UserRole.HOD]),
        )
        .count()
    )
    total_classes = db.query(ClassSection).count()

    # Find distinct departments from active students and active faculty
    student_depts = [
        d[0] for d in db.query(Student.department)
        .distinct()
        .filter(Student.department.isnot(None), Student.is_deleted == False)
        .all()
    ]
    faculty_depts = [
        d[0] for d in db.query(Faculty.department)
        .join(User, Faculty.user_id == User.id)
        .distinct()
        .filter(
            Faculty.department.isnot(None),
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
            User.role.in_([UserRole.FACULTY, UserRole.HOD]),
        )
        .all()
    ]
    depts = sorted(list(set(student_depts) | set(faculty_depts)))

    policy = get_active_policy(db)
    today_sessions_count = db.query(ClassSession).filter(
        ClassSession.date == today_str,
        ClassSession.status != SessionStatus.CANCELLED,
    ).count()

    from sqlalchemy import func as sa_func

    # College-wide & per-department Attendance today aggregated in SQL
    dept_att_rows = (
        db.query(Student.department, AttendanceRecord.status, sa_func.count(AttendanceRecord.id))
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .filter(
            ClassSession.date == today_str,
            ClassSession.status != SessionStatus.CANCELLED,
            Student.is_deleted == False,
        )
        .group_by(Student.department, AttendanceRecord.status)
        .all()
    )
    dept_status_map: dict = {}
    college_status_map: dict = {}
    for s_dept, st, cnt in dept_att_rows:
        college_status_map[st] = college_status_map.get(st, 0) + cnt
        if s_dept:
            dmap = dept_status_map.setdefault(s_dept, {})
            dmap[st] = dmap.get(st, 0) + cnt

    from app.engines.policy_engine import status_counts_from_map

    def _pct_from_map(smap: dict) -> float:
        if not smap or today_sessions_count == 0:
            return 0.0
        c = status_counts_from_map(smap, policy)
        return _safe_percentage(c["present"], c["total"])

    overall_att_pct = _pct_from_map(college_status_map)

    # Batch department counts
    fac_counts = dict(
        db.query(Faculty.department, sa_func.count(Faculty.id))
        .join(User, Faculty.user_id == User.id)
        .filter(
            Faculty.department.isnot(None),
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
            User.role.in_([UserRole.FACULTY, UserRole.HOD]),
        )
        .group_by(Faculty.department)
        .all()
    )
    stu_counts = dict(
        db.query(Student.department, sa_func.count(Student.id))
        .filter(Student.department.isnot(None), Student.is_deleted == False)
        .group_by(Student.department)
        .all()
    )
    cls_counts = dict(
        db.query(Student.department, sa_func.count(sa_func.distinct(ClassSection.id)))
        .join(Student, Student.class_id == ClassSection.id)
        .filter(Student.department.isnot(None), Student.is_deleted == False)
        .group_by(Student.department)
        .all()
    )
    hod_rows = (
        db.query(Faculty.department, Faculty.full_name)
        .join(User, Faculty.user_id == User.id)
        .filter(
            User.role == UserRole.HOD,
            Faculty.department.isnot(None),
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
        )
        .order_by(User.id.asc())
        .all()
    )
    hod_map: dict = {}
    for h_dept, h_name in hod_rows:
        hod_map.setdefault(h_dept, h_name)

    # Department summaries
    dept_summaries = []
    for dept in depts:
        f_count = fac_counts.get(dept, 0)
        s_count = stu_counts.get(dept, 0)
        c_count = cls_counts.get(dept, 0)
        hod_name = hod_map.get(dept, "Unassigned")
        dept_att_pct = _pct_from_map(dept_status_map.get(dept, {}))

        dept_summaries.append({
            "department": dept,
            "hod_name": hod_name,
            "faculty_count": f_count,
            "student_count": s_count,
            "class_count": c_count,
            "today_attendance_rate": dept_att_pct,
        })

    # Pending approvals count (approvals feature removed)
    pending_approvals = 0

    # Active open support tickets submitted by this Principal or for this institution
    open_tickets = (
        db.query(SupportTicket)
        .filter(
            or_(
                SupportTicket.created_by_user_id == current_user.id,
                and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
            ),
            SupportTicket.status.in_([TicketStatus.NEW, TicketStatus.OPEN, TicketStatus.IN_PROGRESS, TicketStatus.WAITING_FOR_PRINCIPAL])
        )
        .count()
    )

    # Unread notifications (authoritative single counting service)
    unread_notifications = NotificationService.get_unread_count(db, current_user.id)

    # Important alerts: classes with attendance below policy minimum threshold (batched — avoids N+1)
    policy_engine = AttendancePolicyEngine(db)
    min_thresh = policy_engine.policy.minimum_percentage
    calc_mode = getattr(policy_engine.policy, "calculation_mode", "RECORD_BASED")
    shortage_classes = []
    classes = db.query(ClassSection).all()
    class_ids = [cs.id for cs in classes]
    active_students = (
        db.query(Student.id, Student.class_id, Student.department)
        .filter(
            Student.class_id.in_(class_ids),
            Student.is_deleted == False,
        )
        .order_by(Student.id.asc())
        .all()
    ) if class_ids else []
    students_by_class: dict = {}
    dept_by_class: dict = {}
    all_stu_ids = []
    for stu_id, cid, s_dept in active_students:
        all_stu_ids.append(stu_id)
        students_by_class.setdefault(cid, []).append(stu_id)
        if s_dept and cid not in dept_by_class:
            dept_by_class[cid] = s_dept

    batch_att = (
        policy_engine.calculate_students_attendance_batch(all_stu_ids, include_recovery=False)
        if all_stu_ids else {}
    )
    for cs in classes:
        c_stu_ids = students_by_class.get(cs.id, [])
        if not c_stu_ids:
            continue
        total_present = 0
        total_eligible = 0
        pct_sum = 0.0
        for sid in c_stu_ids:
            st_att = batch_att.get(sid)
            if not st_att:
                continue
            total_present += st_att["present"]
            total_eligible += st_att["total"]
            pct_sum += st_att["percentage"]
        if calc_mode == "IMPACT_BASED":
            overall_pct = round(pct_sum / len(c_stu_ids), 2)
        else:
            overall_pct = _safe_percentage(total_present, total_eligible)
        if overall_pct < min_thresh:
            shortage_classes.append({
                "class_id": cs.id,
                "class_name": cs.name,
                "department": dept_by_class.get(cs.id, "General"),
                "attendance_rate": overall_pct,
                "total_records": total_eligible,
            })

    shortage_classes.sort(key=lambda x: (x["attendance_rate"], x["class_name"]))

    return {
        "institution": institution,
        "date": today_str,
        "metrics": {
            "total_students": total_students,
            "total_faculty": total_faculty,
            "total_departments": len(depts),
            "total_classes": total_classes,
            "overall_attendance_rate": overall_att_pct,
            "today_sessions_count": today_sessions_count,
            "pending_approvals_count": pending_approvals,
            "open_tickets_count": open_tickets,
            "unread_notifications_count": unread_notifications,
        },
        "departments": dept_summaries,
        "alerts": {
            "shortage_classes_count": len(shortage_classes),
            "shortage_classes": shortage_classes,
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# Module 2: Department Oversight
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/departments")
def get_principal_departments(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    # PERF-N1-002: Batch all per-department lookups with grouped SQL aggregates
    # instead of N+1 queries inside the department loop.
    student_depts = [
        d[0] for d in db.query(Student.department)
        .distinct()
        .filter(Student.department.isnot(None), Student.is_deleted == False)
        .all()
    ]
    faculty_depts = [
        d[0] for d in db.query(Faculty.department)
        .join(User, Faculty.user_id == User.id)
        .distinct()
        .filter(
            Faculty.department.isnot(None),
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
            User.role.in_([UserRole.FACULTY, UserRole.HOD]),
        )
        .all()
    ]
    depts = sorted(list(set(student_depts) | set(faculty_depts)))
    if not depts:
        return []

    # 1. Batch HODs (lowest User.id per department — matches old .order_by(User.id.asc()).first())
    hod_map: Dict[str, tuple[User, Faculty]] = {}
    hod_rows = (
        db.query(User, Faculty)
        .join(Faculty, Faculty.user_id == User.id)
        .filter(
            User.role == UserRole.HOD,
            Faculty.department.in_(depts),
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
        )
        .order_by(User.id.asc())
        .all()
    )
    for u_row, f_row in hod_rows:
        if f_row.department and f_row.department not in hod_map:
            hod_map[f_row.department] = (u_row, f_row)

    # 2. Grouped faculty counts
    f_counts = dict(
        db.query(Faculty.department, func.count(Faculty.id))
        .join(User, Faculty.user_id == User.id)
        .filter(
            Faculty.department.in_(depts),
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
            User.role.in_([UserRole.FACULTY, UserRole.HOD]),
        )
        .group_by(Faculty.department)
        .all()
    )

    # 3. Grouped student counts
    s_counts = dict(
        db.query(Student.department, func.count(Student.id))
        .filter(Student.department.in_(depts), Student.is_deleted == False)
        .group_by(Student.department)
        .all()
    )

    # 4. Distinct (department, class_id) pairs -> class counts & class mapping
    dept_class_pairs = (
        db.query(Student.department, ClassSection.id)
        .join(Student, Student.class_id == ClassSection.id)
        .filter(Student.department.in_(depts), Student.is_deleted == False)
        .distinct()
        .all()
    )
    dept_to_cids: Dict[str, List[int]] = {d: [] for d in depts}
    all_cids: set[int] = set()
    for d_name, cid in dept_class_pairs:
        if d_name in dept_to_cids:
            dept_to_cids[d_name].append(cid)
            all_cids.add(cid)

    # 5. Single batched attendance evaluation across all students in all matched classes
    #    (exact parity with PolicyEngine.calculate_department_attendance_summary!)
    policy_engine = AttendancePolicyEngine(db)
    calc_mode = getattr(policy_engine.policy, "calculation_mode", "RECORD_BASED")
    class_stu_ids: Dict[int, List[int]] = {cid: [] for cid in all_cids}
    all_stu_ids: List[int] = []
    if all_cids:
        stu_rows = (
            db.query(Student.id, Student.class_id)
            .filter(Student.class_id.in_(all_cids), Student.is_deleted == False)
            .order_by(Student.class_id.asc(), Student.roll_number.asc())
            .all()
        )
        for sid, cid in stu_rows:
            class_stu_ids[cid].append(sid)
            all_stu_ids.append(sid)

    batch_att = policy_engine.calculate_students_attendance_batch(all_stu_ids) if all_stu_ids else {}
    class_totals: Dict[int, tuple[float, float, float]] = {}
    for cid, sids in class_stu_ids.items():
        c_pres = 0
        c_elig = 0
        pct_sum = 0.0
        for sid in sids:
            st_att = batch_att.get(sid) or {}
            c_pres += st_att.get("present", 0)
            c_elig += st_att.get("total", 0)
            pct_sum += st_att.get("percentage", 0.0)
        if calc_mode == "IMPACT_BASED" and sids:
            c_pct = round(pct_sum / len(sids), 2)
        else:
            c_pct = _safe_percentage(c_pres, c_elig)
        class_totals[cid] = (c_pres, c_elig, c_pct)

    items = []
    for dept in depts:
        hod_pair = hod_map.get(dept)
        hod = hod_pair[0] if hod_pair else None
        hod_profile = hod_pair[1] if hod_pair else None

        cids = dept_to_cids.get(dept, [])
        if calc_mode == "IMPACT_BASED" and cids:
            rate = round(sum(class_totals[cid][2] for cid in cids) / len(cids), 2)
        else:
            dept_pres = sum(class_totals[cid][0] for cid in cids)
            dept_elig = sum(class_totals[cid][1] for cid in cids)
            rate = _safe_percentage(dept_pres, dept_elig)

        items.append({
            "department": dept,
            "hod_name": hod_profile.full_name if hod_profile else "Unassigned",
            "hod_email": hod.email if hod else None,
            "hod_employee_id": hod_profile.employee_id if hod_profile else None,
            "hod_phone": hod_profile.phone if hod_profile else None,
            "faculty_count": int(f_counts.get(dept, 0)),
            "student_count": int(s_counts.get(dept, 0)),
            "class_count": len(cids),
            "attendance_rate": rate,
        })

    return items


@router.get("/departments/{dept_name}")
def get_department_detail(
    dept_name: str,
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db)
):
    faculty = (
        db.query(Faculty)
        .join(User, Faculty.user_id == User.id)
        .filter(
            Faculty.department == dept_name,
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
            User.role.in_([UserRole.FACULTY, UserRole.HOD]),
        )
        .all()
    )
    students = (
        db.query(Student)
        .outerjoin(ClassSection, Student.class_id == ClassSection.id)
        .filter(Student.department == dept_name, Student.is_deleted == False)
        .order_by(Student.roll_number.asc())
        .all()
    )
    classes = (
        db.query(ClassSection)
        .join(Student, Student.class_id == ClassSection.id)
        .filter(Student.department == dept_name, Student.is_deleted == False)
        .distinct()
        .all()
    )
    substitutions = (
        db.query(FacultySubstitution)
        .filter(FacultySubstitution.department == dept_name)
        .order_by(FacultySubstitution.date.desc())
        .limit(10)
        .all()
    )

    hod = (
        db.query(User)
        .join(Faculty, Faculty.user_id == User.id)
        .filter(
            User.role == UserRole.HOD,
            Faculty.department == dept_name,
            Faculty.is_deleted == False,
            User.is_deleted == False,
            User.is_active == True,
        )
        .order_by(User.id.asc())
        .first()
    )
    hod_profile = hod.faculty_profile if (hod and hod.faculty_profile) else None

    # Cumulative attendance rate for department
    policy = get_active_policy(db)
    dept_records = (
        db.query(AttendanceRecord)
        .join(Student, AttendanceRecord.student_id == Student.id)
        .filter(Student.department == dept_name, Student.is_deleted == False)
        .all()
    )
    if dept_records:
        c_counts = _status_counts(dept_records, policy)
        dept_rate = _safe_percentage(c_counts["present"], c_counts["total"])
    else:
        dept_rate = 0.0

    faculty_list = []
    for f in faculty:
        assigns = (
            db.query(FacultyAssignment)
            .filter(
                or_(
                    FacultyAssignment.faculty_id == f.id,
                    FacultyAssignment.authorized_faculty.any(Faculty.id == f.id)
                )
            )
            .all()
        )
        assigned_subjects = sorted(list({a.subject.name for a in assigns if a.subject}))
        assigned_classes = sorted(list({a.class_section.name for a in assigns if a.class_section}))
        faculty_list.append({
            "id": f.id,
            "employee_id": f.employee_id,
            "full_name": f.full_name,
            "phone": f.phone,
            "email": f.user.email if f.user else None,
            "role": f.user.role.value if f.user else "FACULTY",
            "assigned_subjects": assigned_subjects,
            "assigned_classes": assigned_classes,
            "subjects_count": len(assigned_subjects),
            "classes_count": len(assigned_classes),
        })

    student_list = []
    for s in students:
        student_list.append({
            "id": s.id,
            "roll_number": s.roll_number,
            "full_name": s.full_name,
            "email": s.email,
            "phone": s.phone,
            "class_id": s.class_id,
            "class_name": s.class_section.name if s.class_section else "Unassigned",
            "year": getattr(s.class_section, "grade_level", None) or s.semester or "Year 1",
            "enrollment_status": "Active" if s.is_active else "Inactive",
        })

    class_list = []
    for c in classes:
        cnt = db.query(Student).filter(Student.class_id == c.id, Student.is_deleted == False).count()
        class_list.append({
            "id": c.id,
            "name": c.name,
            "year": getattr(c, "grade_level", None) or getattr(c, "academic_year", None) or "Year 1",
            "semester": getattr(c, "grade_level", None) or "Semester 1",
            "student_count": cnt,
        })

    return {
        "department": dept_name,
        "hod_name": hod_profile.full_name if hod_profile else "Unassigned",
        "hod_email": hod.email if hod else None,
        "hod_phone": hod_profile.phone if hod_profile else None,
        "hod_employee_id": hod_profile.employee_id if hod_profile else None,
        "total_faculty": len(faculty),
        "total_students": len(students),
        "total_classes": len(classes),
        "attendance_rate": dept_rate,
        "faculty": faculty_list,
        "students": student_list,
        "classes": class_list,
        "recent_substitutions": [{
            "id": s.id,
            "date": s.date,
            "absent_faculty": s.absent_faculty.full_name if s.absent_faculty else "N/A",
            "substitute_faculty": s.substitute_faculty.full_name if s.substitute_faculty else "N/A",
            "status": s.status.value if hasattr(s.status, "value") else str(s.status),
            "reason": s.reason,
        } for s in substitutions]
    }


# ─────────────────────────────────────────────────────────────────────────────
# Module 3: Attendance & Academic Monitoring
# ─────────────────────────────────────────────────────────────────────────────

def extract_year_number(y_val: Optional[str]) -> Optional[int]:
    if not y_val:
        return None
    s = str(y_val).strip().lower()
    if s in ["all", "all years", "none", ""]:
        return None
    if "iv" in s or "4" in s or "fourth" in s:
        return 4
    if "iii" in s or "3" in s or "third" in s:
        return 3
    if "ii" in s or "2" in s or "second" in s:
        return 2
    if "i" in s or "1" in s or "first" in s:
        return 1
    return None

def normalize_year_query(y_val: Optional[str]) -> List[str]:
    y_num = extract_year_number(y_val)
    if not y_num:
        return []
    roman = {1: "I", 2: "II", 3: "III", 4: "IV"}[y_num]
    return [
        f"Year {y_num}",
        f"{roman} Year",
        f"Year {roman}",
        f"{y_num} Year",
    ]

@router.get("/attendance")
def get_principal_attendance_monitoring(
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    threshold: Optional[float] = None,
    include_students: bool = Query(True),
    student_limit: Optional[int] = Query(None, ge=0, le=5000),
    student_skip: int = Query(0, ge=0),
    shortage_limit: Optional[int] = Query(None, ge=0, le=5000),
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    target_date = date_str or get_ist_now().strftime("%Y-%m-%d")

    # Discover all distinct departments
    student_depts = [
        d[0] for d in db.query(Student.department)
        .distinct()
        .filter(Student.department.isnot(None), Student.is_deleted == False)
        .all()
    ]
    faculty_depts = [
        d[0] for d in db.query(Faculty.department)
        .join(User, Faculty.user_id == User.id)
        .distinct()
        .filter(Faculty.department.isnot(None), User.is_active == True)
        .all()
    ]
    all_depts = sorted(list(set(student_depts) | set(faculty_depts)))
    if department:
        active_depts = [d for d in all_depts if d.lower() == department.lower()]
        if not active_depts:
            active_depts = [department]
    else:
        active_depts = all_depts

    department_groups = []
    total_inst_enrolled = 0
    total_inst_sessions = 0
    total_inst_present = 0
    total_inst_absent = 0
    total_inst_marked = 0
    total_inst_completed_sessions = 0
    all_classes_flat = []

    policy = get_active_policy(db)

    # PERF-N1-002: Batch HODs, department classes, students, sessions, and records
    # instead of N+1 queries per department and per class.
    hod_map: Dict[str, Faculty] = {}
    if active_depts:
        hod_rows = (
            db.query(User.id, Faculty)
            .join(Faculty, Faculty.user_id == User.id)
            .filter(
                User.role == UserRole.HOD,
                Faculty.department.in_(active_depts),
                Faculty.is_deleted == False,
                User.is_deleted == False,
                User.is_active == True,
            )
            .order_by(User.id.asc())
            .all()
        )
        for _uid, f_row in hod_rows:
            if f_row.department and f_row.department not in hod_map:
                hod_map[f_row.department] = f_row

    dept_classes_map: Dict[str, List[ClassSection]] = {d: [] for d in active_depts}
    all_class_ids: set[int] = set()
    if active_depts:
        classes_q = (
            db.query(Student.department, ClassSection)
            .join(Student, Student.class_id == ClassSection.id)
            .filter(Student.department.in_(active_depts), Student.is_deleted == False)
            .distinct()
        )
        if year:
            y_num = extract_year_number(year)
            if y_num is not None:
                roman = {1: "I", 2: "II", 3: "III", 4: "IV"}[y_num]
                conds = [
                    ClassSection.name.ilike(f"%Year {y_num}%"),
                    ClassSection.name.ilike(f"%{roman} Year%"),
                    ClassSection.name.ilike(f"%Year {roman}%"),
                    ClassSection.grade_level.ilike(f"%Year {y_num}%"),
                    ClassSection.grade_level.ilike(f"%{roman} Year%"),
                    ClassSection.grade_level.ilike(f"%{roman}%"),
                ]
                classes_q = classes_q.filter(or_(*conds))
        if class_id:
            classes_q = classes_q.filter(ClassSection.id == class_id)

        seen_dc: set[tuple[str, int]] = set()
        for d_name, cs in classes_q.order_by(ClassSection.name.asc()).all():
            key = (d_name, cs.id)
            if d_name in dept_classes_map and key not in seen_dc:
                seen_dc.add(key)
                dept_classes_map[d_name].append(cs)
                all_class_ids.add(cs.id)

    # Batch enrolled students keyed by (department, class_id)
    stus_by_dc: Dict[tuple[str, int], List[Student]] = {}
    all_stu_ids: List[int] = []
    if all_class_ids:
        all_stus = (
            db.query(Student)
            .filter(
                Student.class_id.in_(all_class_ids),
                Student.department.in_(active_depts),
                Student.is_deleted == False,
            )
            .order_by(Student.roll_number.asc())
            .all()
        )
        for st in all_stus:
            stus_by_dc.setdefault((st.department, st.class_id), []).append(st)
            all_stu_ids.append(st.id)

    # Batch today's non-cancelled sessions keyed by class_id
    sessions_by_class: Dict[int, List[ClassSession]] = {}
    if all_class_ids:
        sess_rows = (
            db.query(FacultyAssignment.class_id, ClassSession)
            .join(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
            .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
            .filter(
                FacultyAssignment.class_id.in_(all_class_ids),
                ClassSession.date == target_date,
                ClassSession.status != SessionStatus.CANCELLED,
            )
            .all()
        )
        for cid, sess in sess_rows:
            sessions_by_class.setdefault(cid, []).append(sess)

    # Batch today's attendance records keyed by student_id
    records_by_student: Dict[int, List[tuple[AttendanceRecord, ClassSession]]] = {}
    if all_stu_ids:
        rec_rows = (
            db.query(AttendanceRecord, ClassSession)
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .filter(
                ClassSession.date == target_date,
                ClassSession.status != SessionStatus.CANCELLED,
                AttendanceRecord.student_id.in_(all_stu_ids),
            )
            .all()
        )
        for rec, sess in rec_rows:
            records_by_student.setdefault(rec.student_id, []).append((rec, sess))

    for dept in active_depts:
        hod_profile = hod_map.get(dept)
        dept_classes = dept_classes_map.get(dept, [])

        dept_enrolled = 0
        dept_sessions_cnt = 0
        dept_pres = 0
        dept_abs = 0
        dept_marked = 0
        dept_unmarked = 0
        classes_data = []

        for c in dept_classes:
            enrolled_stus = stus_by_dc.get((dept, c.id), [])
            c_enrolled = len(enrolled_stus)
            dept_enrolled += c_enrolled

            c_sessions = sessions_by_class.get(c.id, [])
            c_sessions_cnt = len(c_sessions)

            c_records: List[tuple[AttendanceRecord, ClassSession]] = []
            for s in enrolled_stus:
                c_records.extend(records_by_student.get(s.id, []))

            if c_sessions_cnt == 0 and len(c_records) > 0:
                rec_sess = list({sess.id for (_, sess) in c_records})
                c_sessions_cnt = len(rec_sess)

            c_counts = _status_counts([r for (r, _) in c_records], policy)
            c_pres = c_counts["present"]
            c_abs = c_counts["absent"]
            c_marked = c_counts["total"]
            expected_total = c_enrolled * c_sessions_cnt
            c_unmarked = max(0, expected_total - c_marked) if c_sessions_cnt > 0 else 0

            dept_sessions_cnt += c_sessions_cnt
            dept_pres += c_pres
            dept_abs += c_abs
            dept_marked += c_marked
            dept_unmarked += c_unmarked

            # Status label and percentage
            c_completed_cnt = sum(1 for s in c_sessions if s.status == SessionStatus.COMPLETED)
            total_inst_completed_sessions += c_completed_cnt

            if c_sessions_cnt == 0:
                c_pct = None
                c_status_label = "No sessions today"
            elif c_marked == 0:
                c_pct = None
                c_status_label = "Not recorded"
            else:
                c_pct = _safe_percentage(c_pres, c_marked)
                c_status_label = "Completed" if c_completed_cnt == c_sessions_cnt else "Provisional"

            # Last updated time (chronological datetime max, avoiding 12h string comparison bugs)
            latest_dt = max((r.marked_at for (r, _) in c_records if r.marked_at), default=None)
            latest_time = latest_dt.strftime("%I:%M %p") if latest_dt else None

            # Filter students for drill-down
            student_items = []
            for s in enrolled_stus:
                if search:
                    s_lower = search.lower()
                    if s_lower not in s.full_name.lower() and s_lower not in s.roll_number.lower():
                        continue

                s_recs = [r for (r, _) in c_records if r.student_id == s.id]
                if not s_recs:
                    s_stat = "UNMARKED" if c_sessions_cnt > 0 else "NO_SESSIONS"
                    s_marked_time = None
                else:
                    latest_rec = s_recs[-1]
                    s_stat = latest_rec.status.value if hasattr(latest_rec.status, "value") else str(latest_rec.status)
                    s_marked_time = latest_rec.marked_at.strftime("%I:%M %p") if latest_rec.marked_at else None

                if status:
                    if status.upper() == "PRESENT" and s_stat not in ("PRESENT", "OD"):
                        continue
                    elif status.upper() == "ABSENT" and s_stat != "ABSENT":
                        continue
                    elif status.upper() == "UNMARKED" and s_stat != "UNMARKED":
                        continue

                student_items.append({
                    "student_id": s.id,
                    "roll_number": s.roll_number,
                    "full_name": s.full_name,
                    "status": s_stat,
                    "marked_at": s_marked_time,
                    "class_name": c.name,
                })

            students_total = len(student_items)
            if not include_students:
                paged_students = []
            else:
                eff_s_limit = (
                    student_limit
                    if student_limit is not None
                    else (20 if (class_id is None and not search and not status and len(all_stu_ids) > 200) else 0)
                )
                if eff_s_limit > 0:
                    paged_students = student_items[student_skip : student_skip + eff_s_limit]
                elif student_skip > 0:
                    paged_students = student_items[student_skip:]
                else:
                    paged_students = student_items

            class_obj = {
                "class_id": c.id,
                "class_name": c.name,
                "year": getattr(c, "grade_level", None) or getattr(c, "academic_year", None) or "Year 1",
                "semester": getattr(c, "grade_level", None) or "Semester 1",
                "department": dept,
                "total_enrolled": c_enrolled,
                "sessions_today_count": c_sessions_cnt,
                "completed_sessions_count": c_completed_cnt,
                "present_count": c_pres,
                "absent_count": c_abs,
                "unmarked_count": c_unmarked,
                "attendance_percentage": c_pct,
                "status_label": c_status_label,
                "last_updated_time": latest_time,
                "students": paged_students,
                "students_total": students_total,
                "students_truncated": len(paged_students) < students_total,
            }
            classes_data.append(class_obj)
            all_classes_flat.append(class_obj)

        dept_pct = _safe_percentage(dept_pres, dept_marked) if dept_marked > 0 else (None if dept_sessions_cnt == 0 else 0.0)

        total_inst_enrolled += dept_enrolled
        total_inst_sessions += dept_sessions_cnt
        total_inst_present += dept_pres
        total_inst_absent += dept_abs
        total_inst_marked += dept_marked

        if dept_classes:
            department_groups.append({
                "department": dept,
                "hod_name": hod_profile.full_name if hod_profile else "Unassigned",
                "total_enrolled": dept_enrolled,
                "sessions_count": dept_sessions_cnt,
                "present_count": dept_pres,
                "absent_count": dept_abs,
                "unmarked_count": dept_unmarked,
                "attendance_rate": dept_pct,
                "classes": classes_data,
            })

    overall_pct = _safe_percentage(total_inst_present, total_inst_marked) if total_inst_marked > 0 else 0.0

    # Shortage list (students below policy minimum overall)
    policy_engine = AttendancePolicyEngine(db)
    min_thresh = float(threshold) if threshold is not None else policy_engine.policy.minimum_percentage
    raw_shortage = policy_engine.get_student_shortage_list(class_id=class_id, department=department, threshold=min_thresh)
    shortage_students = []
    for item in raw_shortage:
        if department and item.get("department") and item["department"].lower() != department.lower():
            continue
        if year:
            filter_y = extract_year_number(year)
            if filter_y is not None:
                stu_y = extract_year_number(item.get("year_of_study")) or extract_year_number(item.get("class_name"))
                if stu_y != filter_y:
                    continue
        if class_id and item.get("class_id") and item["class_id"] != class_id:
            continue
        if search:
            q = search.lower()
            name_match = q in item.get("student_name", "").lower()
            roll_match = q in item.get("register_number", "").lower()
            if not (name_match or roll_match):
                continue
        shortage_students.append({
            "student_id": item["student_id"],
            "roll_number": item["register_number"],
            "full_name": item["student_name"],
            "department": item["department"] or "General",
            "class_name": item.get("class_name") or "—",
            "year_of_study": item.get("year_of_study") or "Year not available",
            "attendance_rate": item["percentage"],
            "total_sessions": item["total_periods"],
            "attended_sessions": item["present_periods"],
        })

    # Sort students by lowest attendance percentage first so severe shortages appear on top
    shortage_students.sort(key=lambda x: x["attendance_rate"])

    # Missing / unmarked sessions today (sorted chronologically, excluding cancelled & holidays & future slots)
    from app.services.holiday_service import HolidayService
    now_ist = get_ist_now()
    today_ist_str = now_ist.strftime("%Y-%m-%d")
    current_time_str = now_ist.strftime("%H:%M")

    day_sessions = (
        db.query(ClassSession)
        .filter(
            ClassSession.date == target_date,
            ClassSession.status != SessionStatus.CANCELLED,
        )
        .all()
    )
    unmarked_sessions = []
    seen_entry_ids: set[int] = set()
    completed_entry_ids: set[int] = {
        s.timetable_entry_id
        for s in day_sessions
        if s.timetable_entry_id and s.status == SessionStatus.COMPLETED
    }

    for s in day_sessions:
        if s.status == SessionStatus.COMPLETED:
            continue
        if s.timetable_entry_id:
            seen_entry_ids.add(s.timetable_entry_id)
        tt = s.timetable_entry
        per = tt.period if tt else None
        p_num = per.period_number if per else 999
        if target_date == today_ist_str and per and per.start_time and current_time_str < per.start_time:
            continue
        cls = tt.assignment.class_section if (tt and tt.assignment) else None
        fac_dept = s.faculty.department if s.faculty else "General"
        is_hol, _ = HolidayService.is_slot_holiday_exempt(
            db=db,
            date_str=target_date,
            department=fac_dept if fac_dept != "General" else None,
            period_number=per.period_number if per else None,
        )
        if is_hol:
            continue
        if department and fac_dept.lower() != department.lower():
            continue
        if class_id and cls and cls.id != class_id:
            continue
        if year and cls:
            filter_y = extract_year_number(year)
            if filter_y is not None:
                cls_y = extract_year_number(cls.name) or extract_year_number(cls.grade_level)
                if cls_y != filter_y:
                    continue
        unmarked_sessions.append({
            "session_id": s.id,
            "subject": tt.assignment.subject.name if (tt and tt.assignment and tt.assignment.subject) else "Class Session",
            "faculty": s.faculty.full_name if s.faculty else "N/A",
            "department": fac_dept,
            "period": per.name if per else "Standard Period",
            "period_number": p_num,
            "class_name": cls.name if cls else "",
            "date": s.date,
        })

    # Also surface scheduled timetable entries on target_date that have NO session created yet
    try:
        target_dt_obj = datetime.strptime(target_date, "%Y-%m-%d").date()
        if target_dt_obj <= now_ist.date():
            target_dow = target_dt_obj.strftime("%A")
            sched_entries = (
                db.query(TimetableEntry)
                .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                .join(Period, TimetableEntry.period_id == Period.id)
                .join(ClassSection, FacultyAssignment.class_id == ClassSection.id)
                .filter(func.lower(TimetableEntry.day_of_week) == target_dow.lower())
                .order_by(Period.period_number.asc(), ClassSection.name.asc())
                .all()
            )
            for te in sched_entries:
                if te.id in seen_entry_ids or te.id in completed_entry_ids:
                    continue
                per = te.period
                assign = te.assignment
                cls = assign.class_section if assign else None
                if not (per and assign and cls):
                    continue
                if target_date == today_ist_str and per.start_time and current_time_str < per.start_time:
                    continue
                fac_dept = assign.faculty.department if assign.faculty else None
                if not fac_dept:
                    stu_d = (
                        db.query(Student.department)
                        .filter(Student.class_id == cls.id, Student.is_active == True, Student.is_deleted == False, Student.department.isnot(None))
                        .first()
                    )
                    fac_dept = stu_d[0] if stu_d else "General"
                is_hol, _ = HolidayService.is_slot_holiday_exempt(
                    db=db,
                    date_str=target_date,
                    department=fac_dept if fac_dept != "General" else None,
                    period_number=per.period_number,
                )
                if is_hol:
                    continue
                if department and fac_dept.lower() != department.lower():
                    continue
                if class_id and cls.id != class_id:
                    continue
                if year:
                    filter_y = extract_year_number(year)
                    if filter_y is not None:
                        cls_y = extract_year_number(cls.name) or extract_year_number(cls.grade_level)
                        if cls_y != filter_y:
                            continue
                unmarked_sessions.append({
                    "session_id": None,
                    "subject": assign.subject.name if assign.subject else "Class Session",
                    "faculty": assign.display_faculty_name,
                    "department": fac_dept,
                    "period": per.name,
                    "period_number": per.period_number,
                    "class_name": cls.name,
                    "date": target_date,
                })
    except ValueError:
        pass

    unmarked_sessions.sort(key=lambda u: (u.get("period_number", 999), u.get("department", ""), u.get("class_name", "")))

    eff_shortage_limit = (
        shortage_limit
        if shortage_limit is not None
        else (100 if (class_id is None and not search and len(all_stu_ids) > 200) else 0)
    )
    paged_shortage = shortage_students[:eff_shortage_limit] if eff_shortage_limit > 0 else shortage_students

    return {
        "date": target_date,
        "summary": {
            "total_marked_records": total_inst_marked,
            "present_count": total_inst_present,
            "late_count": 0,
            "absent_count": total_inst_absent,
            "excused_count": 0,
            "attendance_rate": overall_pct,
            "total_enrolled": total_inst_enrolled,
            "total_scheduled_sessions": total_inst_sessions,
            "completed_sessions": total_inst_completed_sessions,
        },
        "department_groups": department_groups,
        "classes": all_classes_flat,
        "shortage_students": paged_shortage,
        "shortage_total_count": len(shortage_students),
        "shortage_threshold": min_thresh,
        "missing_sessions": unmarked_sessions,
        "pagination": {
            "include_students": include_students,
            "student_skip": student_skip,
            "student_limit": student_limit if student_limit is not None else (20 if (class_id is None and not search and not status and len(all_stu_ids) > 200) else None),
            "shortage_limit": eff_shortage_limit if eff_shortage_limit > 0 else None,
        },
    }


# ─────────────────────────────────────────────────────────────────────────────
# Module 5: Reports & Exports
# ─────────────────────────────────────────────────────────────────────────────

# ── Custom Attendance Report Options, Preview, and Exports ───────────────────

@router.get("/reports/options")
def get_principal_report_options(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    student_depts = [
        d[0] for d in db.query(Student.department)
        .distinct()
        .filter(Student.department.isnot(None), Student.is_deleted == False)
        .all()
    ]
    faculty_depts = [
        d[0] for d in db.query(Faculty.department)
        .join(User, Faculty.user_id == User.id)
        .distinct()
        .filter(Faculty.department.isnot(None), User.is_active == True, User.role.in_([UserRole.FACULTY, UserRole.HOD]))
        .all()
    ]
    depts = sorted(list(set(student_depts) | set(faculty_depts)))

    classes = db.query(ClassSection).order_by(ClassSection.name.asc()).all()
    classes_list = []
    for c in classes:
        first_stu = db.query(Student.department).filter(Student.class_id == c.id, Student.is_deleted == False).first()
        dept_name = first_stu[0] if (first_stu and first_stu[0]) else "General"
        classes_list.append({
            "id": c.id,
            "name": c.name,
            "department": dept_name,
            "grade_level": c.grade_level or c.academic_year or "—",
            "academic_year": c.academic_year or ""
        })

    latest_session = db.query(ClassSession.date).order_by(ClassSession.date.desc()).first()
    default_date = latest_session[0] if latest_session else date_type.today().isoformat()

    return {
        "institution": institution,
        "departments": ["All Departments"] + depts,
        "classes": classes_list,
        "years": ["All Years", "1st Year", "2nd Year", "3rd Year", "4th Year"],
        "statuses": ["All Statuses", "Present", "Absent"],
        "default_from_date": default_date,
        "default_to_date": default_date
    }


@router.get("/reports/custom/preview")
def get_principal_custom_report_preview(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    f_date = from_date or date or date_str or date_type.today().isoformat()
    t_date = to_date or f_date
    return build_custom_attendance_dataset(
        db=db,
        institution=institution,
        from_date=f_date,
        to_date=t_date,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search
    )


@router.get("/reports/custom/excel")
def download_principal_custom_report_excel(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    f_date = from_date or date or date_str or date_type.today().isoformat()
    t_date = to_date or f_date
    content = export_custom_attendance_excel(
        db=db,
        institution=institution,
        from_date=f_date,
        to_date=t_date,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search
    )
    date_tag = f_date if f_date == t_date else f"{f_date}_to_{t_date}"
    dept_tag = f"_{department.replace(' ', '_')}" if department and department != "All Departments" else ""
    filename = f"Custom_Attendance_Report_{institution.replace(' ', '_')}{dept_tag}_{date_tag}.xlsx"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/custom/pdf")
def download_principal_custom_report_pdf(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    f_date = from_date or date or date_str or date_type.today().isoformat()
    t_date = to_date or f_date
    content = export_custom_attendance_pdf(
        db=db,
        institution=institution,
        from_date=f_date,
        to_date=t_date,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search
    )
    date_tag = f_date if f_date == t_date else f"{f_date}_to_{t_date}"
    dept_tag = f"_{department.replace(' ', '_')}" if department and department != "All Departments" else ""
    filename = f"Custom_Attendance_Report_{institution.replace(' ', '_')}{dept_tag}_{date_tag}.pdf"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/attendance/excel")
@router.get("/reports/college-attendance/excel")
def download_principal_attendance_excel(
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    target_date = date or date_str or date_type.today().isoformat()
    content = export_college_attendance_excel(
        db,
        institution,
        target_date,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search
    )
    filename = f"College_Attendance_{institution.replace(' ', '_')}_{target_date}.xlsx"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/attendance/pdf")
@router.get("/reports/college-attendance/pdf")
def download_principal_attendance_pdf(
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    target_date = date or date_str or date_type.today().isoformat()
    content = export_college_attendance_pdf(
        db,
        institution,
        target_date,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search
    )
    filename = f"College_Attendance_{institution.replace(' ', '_')}_{target_date}.pdf"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/attendance")
@router.get("/reports/college-attendance")
def download_principal_attendance_dispatcher(
    format: str = "pdf",
    date: Optional[str] = None,
    date_str: Optional[str] = None,
    department: Optional[str] = None,
    year: Optional[str] = None,
    class_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    if format.lower() == "excel" or format.lower() == "xlsx":
        return download_principal_attendance_excel(
            date=date,
            date_str=date_str,
            department=department,
            year=year,
            class_id=class_id,
            status=status,
            search=search,
            current_user=current_user,
            institution=institution,
            db=db
        )
    return download_principal_attendance_pdf(
        date=date,
        date_str=date_str,
        department=department,
        year=year,
        class_id=class_id,
        status=status,
        search=search,
        current_user=current_user,
        institution=institution,
        db=db
    )


@router.get("/reports/departments/excel")
@router.get("/reports/department-performance/excel")
def download_principal_departments_excel(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    content = export_department_performance_excel(db, institution)
    filename = f"Department_Oversight_{institution.replace(' ', '_')}.xlsx"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/departments/pdf")
@router.get("/reports/department-performance/pdf")
def download_principal_departments_pdf(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    content = export_department_performance_pdf(db, institution)
    filename = f"Department_Oversight_{institution.replace(' ', '_')}.pdf"
    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/reports/departments")
@router.get("/reports/department-performance")
def download_principal_departments_dispatcher(
    format: str = "pdf",
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    if format.lower() == "excel" or format.lower() == "xlsx":
        return download_principal_departments_excel(current_user=current_user, institution=institution, db=db)
    return download_principal_departments_pdf(current_user=current_user, institution=institution, db=db)


# Module 6: Communication & Issues
# ─────────────────────────────────────────────────────────────────────────────

class CreateAnnouncementRequest(BaseModel):
    title: str
    content: str
    priority: str = "NORMAL"
    target_audience: str = "ALL"


@router.get("/communications")
def get_principal_communications(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    announcements = (
        db.query(CollegeAnnouncement)
        .filter(
            CollegeAnnouncement.is_active == True,
            or_(CollegeAnnouncement.institution == institution, CollegeAnnouncement.institution == "ALL", CollegeAnnouncement.institution.is_(None))
        )
        .order_by(CollegeAnnouncement.created_at.desc())
        .limit(50)
        .all()
    )

    return [{
        "id": a.id,
        "title": a.title,
        "content": a.content,
        "priority": a.priority.value if hasattr(a.priority, "value") else str(a.priority),
        "target_audience": a.target_audience,
        "institution": a.institution,
        "created_at": serialize_utc_iso(a.created_at),
    } for a in announcements]


@router.post("/communications")
def create_principal_announcement(
    data: CreateAnnouncementRequest,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    clean_title = data.title.strip()
    clean_content = data.content.strip()
    if not clean_title or not clean_content:
        raise HTTPException(status_code=400, detail="Title and content are required.")

    priority_map = {
        "NORMAL": AnnouncementPriority.NORMAL,
        "IMPORTANT": AnnouncementPriority.IMPORTANT,
        "URGENT": AnnouncementPriority.URGENT,
    }
    p_enum = priority_map.get(data.priority.upper(), AnnouncementPriority.NORMAL)

    announcement = CollegeAnnouncement(
        title=clean_title,
        content=clean_content,
        priority=p_enum,
        target_audience=data.target_audience.upper(),
        institution=institution,
        created_by_user_id=current_user.id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(announcement)

    _add_audit(
        db, current_user.id, "PUBLISH_COLLEGE_ANNOUNCEMENT",
        f"Principal published announcement: '{clean_title}'",
        target=f"Announcement #{clean_title}"
    )

    db.commit()
    db.refresh(announcement)

    # Immediately dispatch in-app notifications and FCM push to eligible audience
    dispatch_res = NotificationService.dispatch_college_announcement(
        db=db,
        announcement=announcement,
        sender_user=current_user,
    )
    sync_bus.publish(entity="announcements", action="CREATE", entity_id=announcement.id)
    sync_bus.publish(entity="notifications", action="ANNOUNCEMENT_CREATE", entity_id=announcement.id)

    return {
        "message": "Announcement published successfully.",
        "id": announcement.id,
        "title": announcement.title,
        "target_audience": announcement.target_audience,
        "priority": announcement.priority.value if hasattr(announcement.priority, "value") else str(announcement.priority),
        "dispatched_count": dispatch_res.get("recipients_count", 0),
        "devices_targeted": dispatch_res.get("devices_targeted", 0),
        "devices_sent": dispatch_res.get("devices_sent", 0),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Module 7: Support & Helpdesk
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/support-tickets")
async def create_principal_support_ticket(
    request: Request,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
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

    clean_title = title.strip()
    clean_desc = description.strip()
    if not clean_title or not clean_desc:
        raise HTTPException(status_code=400, detail="Ticket title and description cannot be empty.")

    prio_map = {
        "LOW": TicketPriority.LOW,
        "NORMAL": TicketPriority.NORMAL,
        "HIGH": TicketPriority.HIGH,
        "URGENT": TicketPriority.URGENT,
    }
    priority_enum = prio_map.get(priority.upper(), TicketPriority.NORMAL)

    saved_path = None
    orig_name = None
    if attachment and attachment.filename:
        # Validate attachment extension
        ext = os.path.splitext(attachment.filename)[1].lower()
        if ext not in [".png", ".jpg", ".jpeg", ".pdf", ".txt", ".csv", ".xlsx"]:
            raise HTTPException(status_code=400, detail=f"File extension '{ext}' is not permitted.")
        
        orig_name = os.path.basename(attachment.filename)
        unique_fname = f"PRIN_{int(datetime.now(timezone.utc).timestamp())}_{secrets.token_hex(4)}{ext}"
        saved_path = os.path.join(ATTACHMENT_DIR, unique_fname)
        with open(saved_path, "wb") as f_out:
            shutil.copyfileobj(attachment.file, f_out)

    ticket_num = _generate_ticket_number(db, prefix="PRIN")

    ticket = SupportTicket(
        ticket_number=ticket_num,
        title=clean_title,
        description=clean_desc,
        category=category.strip(),
        priority=priority_enum,
        status=TicketStatus.NEW,
        department=institution,  # Scoped to institution
        institution=institution,
        creator_role="PRINCIPAL",
        created_by_user_id=current_user.id,
        attachment_path=saved_path,
        attachment_name=orig_name,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    db.add(ticket)
    db.flush()

    # Initial message
    init_msg = TicketMessage(
        ticket_id=ticket.id,
        sender_user_id=current_user.id,
        sender_role="PRINCIPAL",
        message=clean_desc,
        attachment_path=saved_path,
        attachment_name=orig_name,
        is_read=True,  # Sender already read their own message
        created_at=datetime.now(timezone.utc),
    )
    db.add(init_msg)

    _add_audit(
        db, current_user.id, "CREATE_PRINCIPAL_TICKET",
        f"Principal created support ticket {ticket_num}: '{clean_title}'",
        target=ticket_num
    )

    # Notify Super Admins
    _notify_super_admins(
        db,
        f"New Principal Ticket: {ticket_num}",
        f"Principal of {institution} submitted: '{clean_title}' ({priority_enum.value})"
    )

    db.commit()
    db.refresh(ticket)
    sync_bus.publish(entity="support_tickets", action="CREATE", entity_id=ticket.id, user_id=current_user.id)

    return {
        "message": "Support ticket created successfully.",
        "id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "status": ticket.status.value,
        "priority": ticket.priority.value,
        "created_at": serialize_utc_iso(ticket.created_at),
    }


@router.get("/support-tickets")
def get_principal_support_tickets(
    status: Optional[str] = None,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    query = db.query(SupportTicket).filter(
        or_(
            SupportTicket.created_by_user_id == current_user.id,
            and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
        )
    )

    if status and status.upper() != "ALL":
        query = query.filter(SupportTicket.status == status.upper())

    tickets = query.order_by(SupportTicket.updated_at.desc()).all()

    items = []
    for t in tickets:
        # Check unread admin replies for this Principal
        unread_admin = (
            db.query(TicketMessage)
            .filter(
                TicketMessage.ticket_id == t.id,
                TicketMessage.sender_role == "ADMIN",
                TicketMessage.is_read == False
            )
            .count()
        )

        items.append({
            "id": t.id,
            "ticket_number": t.ticket_number,
            "title": t.title,
            "category": t.category,
            "priority": t.priority.value if hasattr(t.priority, "value") else str(t.priority),
            "status": t.status.value if hasattr(t.status, "value") else str(t.status),
            "unread_admin_replies": unread_admin,
            "created_at": serialize_utc_iso(t.created_at),
            "updated_at": serialize_utc_iso(t.updated_at),
        })
    return items


def _find_principal_ticket(db: Session, ticket_id: Any, current_user_id: int, institution: str) -> Optional[SupportTicket]:
    """Helper to resolve a Principal support ticket by numeric ID or ticket_number."""
    ticket = None
    if str(ticket_id).isdigit():
        ticket = db.query(SupportTicket).filter(
            SupportTicket.id == int(ticket_id),
            or_(
                SupportTicket.created_by_user_id == current_user_id,
                and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
            )
        ).first()
    if not ticket:
        ticket = db.query(SupportTicket).filter(
            SupportTicket.ticket_number == str(ticket_id).strip(),
            or_(
                SupportTicket.created_by_user_id == current_user_id,
                and_(SupportTicket.institution == institution, SupportTicket.creator_role == "PRINCIPAL")
            )
        ).first()
    return ticket

@router.get("/support-tickets/{ticket_id}")
def get_principal_support_ticket_detail(
    ticket_id: str,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    ticket = _find_principal_ticket(db, ticket_id, current_user.id, institution)
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found.")

    # Mark admin messages as read
    db.query(TicketMessage).filter(
        TicketMessage.ticket_id == ticket.id,
        TicketMessage.sender_role == "ADMIN",
        TicketMessage.is_read == False
    ).update({
        TicketMessage.is_read: True,
        TicketMessage.read_at: datetime.now(timezone.utc)
    }, synchronize_session=False)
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
        "attachment_name": ticket.attachment_name,
        "created_at": serialize_utc_iso(ticket.created_at),
        "updated_at": serialize_utc_iso(ticket.updated_at),
        "resolved_at": serialize_utc_iso(ticket.resolved_at),
        "closed_at": serialize_utc_iso(ticket.closed_at),
        "messages": [{
            "id": m.id,
            "sender_role": m.sender_role,
            "sender_name": "Super Admin" if m.sender_role == "ADMIN" else "Principal",
            "message": m.message,
            "attachment_name": m.attachment_name,
            "is_read": m.is_read,
            "created_at": serialize_utc_iso(m.created_at),
        } for m in messages]
    }


class PrincipalTicketReplyRequest(BaseModel):
    message: str


@router.post("/support-tickets/{ticket_id}/reply")
def reply_principal_support_ticket(
    ticket_id: str,
    data: PrincipalTicketReplyRequest,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    ticket = _find_principal_ticket(db, ticket_id, current_user.id, institution)
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found.")

    clean_msg = data.message.strip()
    if not clean_msg:
        raise HTTPException(status_code=400, detail="Reply message cannot be empty.")

    msg = TicketMessage(
        ticket_id=ticket.id,
        sender_user_id=current_user.id,
        sender_role="PRINCIPAL",
        message=clean_msg,
        is_read=False,
        created_at=datetime.now(timezone.utc),
    )
    db.add(msg)

    # Status update: if closed or resolved, reopen to IN_PROGRESS
    if ticket.status in [TicketStatus.RESOLVED, TicketStatus.CLOSED, TicketStatus.WAITING_FOR_PRINCIPAL]:
        ticket.status = TicketStatus.IN_PROGRESS
    ticket.updated_at = datetime.now(timezone.utc)

    _add_audit(
        db, current_user.id, "REPLY_PRINCIPAL_TICKET",
        f"Principal replied to ticket {ticket.ticket_number}",
        target=ticket.ticket_number
    )

    _notify_super_admins(
        db,
        f"Principal Replied: {ticket.ticket_number}",
        f"New message from Principal: {clean_msg[:120]}..."
    )

    db.commit()
    sync_bus.publish(entity="support_tickets", action="REPLY", entity_id=ticket.id, user_id=current_user.id)

    return {"message": "Reply sent successfully.", "message_id": msg.id}


@router.post("/support-tickets/{ticket_id}/close")
def close_principal_support_ticket(
    ticket_id: str,
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
    db: Session = Depends(get_db)
):
    ticket = _find_principal_ticket(db, ticket_id, current_user.id, institution)
    if not ticket:
        raise HTTPException(status_code=404, detail="Support ticket not found.")

    ticket.status = TicketStatus.CLOSED
    ticket.closed_at = datetime.now(timezone.utc)
    ticket.updated_at = datetime.now(timezone.utc)

    _add_audit(
        db, current_user.id, "CLOSE_PRINCIPAL_TICKET",
        f"Principal closed ticket {ticket.ticket_number}",
        target=ticket.ticket_number
    )

    db.commit()
    sync_bus.publish(entity="support_tickets", action="CLOSE", entity_id=ticket.id)

    return {"message": "Support ticket closed successfully.", "ticket_number": ticket.ticket_number}


# ─────────────────────────────────────────────────────────────────────────────
# Module 8: Notifications
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/notifications")
def get_principal_notifications(
    limit: int = 50,
    skip: int = 0,
    unread_only: bool = False,
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db)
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

    return [{
        "id": n.id,
        "title": n.title,
        "body": n.body,
        "channel_id": n.channel_id,
        "data_payload": n.data_payload,
        "notification_type": n.notification_type,
        "is_pinned": bool(getattr(n, "is_pinned", False) or False),
        "is_read": bool(n.is_read) if n.is_read is not None else False,
        "created_at": serialize_utc_iso(n.created_at),
    } for n in notifs]


@router.post("/notifications/{notif_id}/read")
def mark_principal_notification_read(
    notif_id: int,
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db)
):
    success = NotificationService.mark_notification_as_read(db=db, log_id=notif_id, user_id=current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found.")

    sync_bus.publish(entity="notifications", action="READ", entity_id=notif_id, user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    return {"success": True, "id": notif_id, **counts, "message": "Notification marked as read."}


@router.post("/notifications/read-all")
def mark_all_principal_notifications_read(
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db)
):
    marked_count = NotificationService.mark_all_notifications_as_read(db=db, user_id=current_user.id)
    sync_bus.publish(entity="notifications", action="READ_ALL", user_id=current_user.id)
    counts = NotificationService.get_user_notification_counts(db=db, user_id=current_user.id)
    return {"success": True, "count": marked_count, **counts, "message": "All notifications marked as read."}


@router.delete("/notifications/{notif_id}")
@router.post("/notifications/{notif_id}/delete")
def delete_principal_notification(
    notif_id: int,
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db),
):
    """
    Soft-deletes an individual notification belonging to the authenticated Principal user.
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
            status_code=404,
            detail="Notification not found or access denied",
        )
    if getattr(log, "is_pinned", False):
        raise HTTPException(
            status_code=400,
            detail="Pinned notifications cannot be deleted. Please unpin before deleting.",
        )

    success = NotificationService.soft_delete_notification(
        db=db, log_id=notif_id, user_id=current_user.id
    )
    if not success:
        raise HTTPException(
            status_code=400,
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
# Module 9: Activity & Audit Trail
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/audit-logs")
def get_principal_audit_logs(
    limit: int = 50,
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db)
):
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )

    return [{
        "id": l.id,
        "action": l.action,
        "target": l.target,
        "details": l.details,
        "created_at": serialize_utc_iso(l.timestamp),
    } for l in logs]


# ─────────────────────────────────────────────────────────────────────────────
# Module 10: My Preferences
# ─────────────────────────────────────────────────────────────────────────────

class UpdatePreferencesRequest(BaseModel):
    email_alerts: Optional[bool] = None
    daily_digest: Optional[bool] = None
    shortage_threshold: Optional[int] = None
    theme: Optional[str] = None


@router.get("/preferences")
def get_principal_preferences(
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db)
):
    pref = db.query(PrincipalPreference).filter(PrincipalPreference.user_id == current_user.id).first()
    if not pref:
        pref = PrincipalPreference(user_id=current_user.id)
        db.add(pref)
        db.commit()
        db.refresh(pref)

    return {
        "email_alerts": pref.email_alerts,
        "daily_digest": pref.daily_digest,
        "shortage_threshold": pref.shortage_threshold,
        "theme": pref.theme,
    }


@router.put("/preferences")
def update_principal_preferences(
    data: UpdatePreferencesRequest,
    current_user: User = Depends(require_principal_or_admin),
    db: Session = Depends(get_db)
):
    pref = db.query(PrincipalPreference).filter(PrincipalPreference.user_id == current_user.id).first()
    if not pref:
        pref = PrincipalPreference(user_id=current_user.id)
        db.add(pref)

    if data.email_alerts is not None:
        pref.email_alerts = data.email_alerts
    if data.daily_digest is not None:
        pref.daily_digest = data.daily_digest
    if data.shortage_threshold is not None:
        if 50 <= data.shortage_threshold <= 100:
            pref.shortage_threshold = data.shortage_threshold
    if data.theme is not None:
        if data.theme.upper() in ["LIGHT", "DARK", "SYSTEM"]:
            pref.theme = data.theme.upper()

    pref.updated_at = datetime.now(timezone.utc)
    db.commit()
    sync_bus.publish(entity="policies", action="PRINCIPAL_PREFERENCES_UPDATE", user_id=current_user.id)

    return {
        "message": "Preferences updated successfully.",
        "preferences": {
            "email_alerts": pref.email_alerts,
            "daily_digest": pref.daily_digest,
            "shortage_threshold": pref.shortage_threshold,
            "theme": pref.theme,
        }
    }


# ─────────────────────────────────────────────────────────────────────────────
# Module 11: Principal Profile & Account Self-Service
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/profile")
def get_principal_profile(
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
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
        "institution": institution,
        "role": current_user.role.value,
        "is_active": current_user.is_active,
        "avatar_id": resolve_faculty_avatar(avatar_id, current_user.username),
        "created_at": serialize_utc_iso(current_user.created_at),
        "message": "Principal profile retrieved successfully",
    }


@router.patch("/profile")
@router.put("/profile")
def update_principal_profile(
    body: Dict[str, Any],
    current_user: User = Depends(require_principal_or_admin),
    institution: str = Depends(get_current_principal_institution_or_admin),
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
        db, current_user.id, "UPDATE_PRINCIPAL_PROFILE",
        f"Principal {current_user.username} updated profile contact details",
        target=f"User #{current_user.id}"
    )

    db.commit()

    return get_principal_profile(current_user=current_user, institution=institution, db=db)
