import os
import sys

def patch_all():
    # -------------------------------------------------------------
    # 1. Patch app/engines/attendance_engine.py
    # -------------------------------------------------------------
    with open('app/engines/attendance_engine.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # Imports
    if 'from typing import Dict, Any, List, Optional, Tuple' not in content:
        content = content.replace(
            'from typing import Dict, Any, List, Optional',
            'from typing import Dict, Any, List, Optional, Tuple'
        )

    if 'from app.models.user import Faculty, User, UserRole' not in content:
        content = content.replace(
            'from app.models.user import Faculty',
            'from app.models.user import Faculty, User, UserRole'
        )

    # Resolvers definition
    if 'def resolve_attendance_marker(' not in content:
        resolvers_code = '''
def resolve_attendance_marker(
    rec: AttendanceRecord,
    sess: Optional[ClassSession] = None,
    db: Optional[Session] = None
) -> Tuple[str, Optional[str], Optional[int]]:
    """
    Authoritatively resolves the original marking faculty or user of an attendance record.
    Returns: (display_name, employee_id, faculty_id)
    - If marked by a user with a faculty profile: returns (faculty.full_name, faculty.employee_id, faculty.id)
    - If marked by an admin: returns (f"Admin ({user.username})", None, None)
    - If marked by HOD/Principal: returns (f"{role} ({user.username})", None, None)
    - If rec.marked_by_user is not loaded but rec.marked_by_user_id exists: queries User if db provided
    - If no marked_by_user_id exists on record, checks sess.submitted_by_faculty or sess.faculty
    - If no historical link exists: returns ("Unknown historical marker", None, None)
    Never fabricates fake names.
    """
    if rec is None:
        return ("Unknown historical marker", None, None)

    user = getattr(rec, "marked_by_user", None)
    if not user and getattr(rec, "marked_by_user_id", None) and db is not None:
        user = db.query(User).filter(User.id == rec.marked_by_user_id).first()

    if user:
        if getattr(user, "faculty_profile", None):
            fac = user.faculty_profile
            return (fac.full_name, fac.employee_id, fac.id)
        role_val = user.role.value if hasattr(user.role, "value") else str(user.role)
        if role_val in ("ADMIN", "HOD", "PRINCIPAL"):
            return (f"{role_val.capitalize()} ({user.username})", None, None)
        return (user.username, None, None)

    s = sess or getattr(rec, "session", None)
    if not s and getattr(rec, "session_id", None) and db is not None:
        s = db.query(ClassSession).filter(ClassSession.id == rec.session_id).first()

    if s:
        if getattr(s, "submitted_by_faculty", None):
            fac = s.submitted_by_faculty
            return (fac.full_name, fac.employee_id, fac.id)
        if getattr(s, "faculty", None):
            fac = s.faculty
            return (fac.full_name, fac.employee_id, fac.id)

    return ("Unknown historical marker", None, None)


def resolve_attendance_modifier(
    rec: AttendanceRecord,
    db: Optional[Session] = None
) -> Optional[str]:
    """
    Authoritatively resolves the last modifier of an attendance record.
    Returns: display_name or None
    """
    if rec is None:
        return None
    user = getattr(rec, "last_modified_by", None)
    if not user and getattr(rec, "last_modified_by_user_id", None) and db is not None:
        user = db.query(User).filter(User.id == rec.last_modified_by_user_id).first()

    if user:
        if getattr(user, "faculty_profile", None):
            return user.faculty_profile.full_name
        role_val = user.role.value if hasattr(user.role, "value") else str(user.role)
        if role_val in ("ADMIN", "HOD", "PRINCIPAL"):
            return f"{role_val.capitalize()} ({user.username})"
        return user.username
    return None
'''
        content = content.replace(
            'logger = logging.getLogger(__name__)',
            'logger = logging.getLogger(__name__)' + resolvers_code
        )

    # Patch get_session_details_with_roster
    old_roster_append = '''        student_roster.append({
            "student_id": st.id,
            "roll_number": st.roll_number,
            "full_name": st.full_name,
            "email": st.email,
            "attendance_status": att_status,
            "confidence": att.confidence if att else None,
            "recognized_via": att.recognized_via.value if att else None,
            "marked_at": att.marked_at.isoformat() if att and att.marked_at else None
        })'''

    new_roster_append = '''        marker_name, marker_emp, marker_fid = resolve_attendance_marker(att, session, db) if att else (None, None, None)
        modifier_name = resolve_attendance_modifier(att, db) if att else None
        student_roster.append({
            "student_id": st.id,
            "roll_number": st.roll_number,
            "full_name": st.full_name,
            "email": st.email,
            "attendance_status": att_status,
            "confidence": att.confidence if att else None,
            "recognized_via": att.recognized_via.value if att else None,
            "marked_by_name": marker_name,
            "marked_by_employee_id": marker_emp,
            "marked_by_faculty_id": marker_fid,
            "last_modified_by_name": modifier_name,
            "last_modified_at": att.updated_at.isoformat() if att and att.updated_at else None,
            "marked_at": att.marked_at.isoformat() if att and att.marked_at else None
        })'''

    if old_roster_append in content:
        content = content.replace(old_roster_append, new_roster_append)

    # Patch session submission tracking in get_session_details_with_roster return
    old_session_return = '''        "faculty_id": session.faculty_id,
        "faculty_name": session.faculty.full_name if session.faculty else None,'''

    new_session_return = '''        "faculty_id": session.faculty_id,
        "faculty_name": session.faculty.full_name if session.faculty else None,
        "submitted_by_faculty_id": session.submitted_by_faculty_id,
        "submitted_by_faculty_name": session.submitted_by_faculty.full_name if session.submitted_by_faculty else (session.faculty.full_name if session.faculty else None),
        "last_modified_by_user_id": session.last_modified_by_user_id,
        "last_modified_at": session.last_modified_at.isoformat() if session.last_modified_at else None,'''

    if old_session_return in content:
        content = content.replace(old_session_return, new_session_return)

    # Patch submit_faculty_attendance
    old_fac_upsert = '''        if existing_record:
            existing_record.status = st_val
            existing_record.od_reason = od_r
            existing_record.recognized_via = source
            existing_record.review_status = ReviewStatus.APPROVED
            existing_record.marked_by_user_id = user_id
            existing_record.marked_at = now_utc
        else:
            rec = AttendanceRecord(
                session_id=session.id,
                student_id=sid,
                status=st_val,
                confidence=100.0,
                recognized_via=source,
                review_status=ReviewStatus.APPROVED,
                od_reason=od_r,
                marked_by_user_id=user_id,
                marked_at=now_utc
            )
            db.add(rec)'''

    new_fac_upsert = '''        if existing_record:
            old_status = existing_record.status.value if hasattr(existing_record.status, "value") else str(existing_record.status)
            new_status_str = st_val.value if hasattr(st_val, "value") else str(st_val)
            if old_status != new_status_str:
                audit = AttendanceAuditHistory(
                    session_id=session.id,
                    attendance_record_id=existing_record.id,
                    student_id=sid,
                    action="STATUS_CHANGE",
                    old_status=old_status,
                    new_status=new_status_str,
                    changed_by_user_id=user_id,
                    changed_by_role="FACULTY",
                    timestamp=now_utc
                )
                db.add(audit)
            existing_record.status = st_val
            existing_record.od_reason = od_r
            existing_record.recognized_via = source
            existing_record.review_status = ReviewStatus.APPROVED
            # Preserve original marker
            if not existing_record.marked_by_user_id:
                existing_record.marked_by_user_id = user_id
            existing_record.last_modified_by_user_id = user_id
            existing_record.updated_at = now_utc
        else:
            new_status_str = st_val.value if hasattr(st_val, "value") else str(st_val)
            rec = AttendanceRecord(
                session_id=session.id,
                student_id=sid,
                status=st_val,
                confidence=100.0,
                recognized_via=source,
                review_status=ReviewStatus.APPROVED,
                od_reason=od_r,
                marked_by_user_id=user_id,
                last_modified_by_user_id=user_id,
                marked_at=now_utc,
                updated_at=now_utc
            )
            db.add(rec)
            db.flush()
            audit = AttendanceAuditHistory(
                session_id=session.id,
                attendance_record_id=rec.id,
                student_id=sid,
                action="INITIAL_SUBMISSION",
                old_status=None,
                new_status=new_status_str,
                changed_by_user_id=user_id,
                changed_by_role="FACULTY",
                timestamp=now_utc
            )
            db.add(audit)

    if not session.submitted_by_faculty_id:
        session.submitted_by_faculty_id = faculty_id
    if not session.first_submitted_at:
        session.first_submitted_at = now_utc
    session.last_modified_by_user_id = user_id
    session.last_modified_at = now_utc'''

    if old_fac_upsert in content:
        content = content.replace(old_fac_upsert, new_fac_upsert)

    # Patch notification call in submit_faculty_attendance
    old_fac_notif = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session.id,
            records_data=records,
        )'''

    new_fac_notif = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session.id,
            records_data=records,
            faculty_id=faculty_id,
            acting_user_id=user_id,
        )'''

    if old_fac_notif in content:
        content = content.replace(old_fac_notif, new_fac_notif)

    # Patch submit_class_advisor_attendance
    old_adv_upsert = '''        if existing_rec:
            existing_rec.status = st_val
            existing_rec.od_reason = od_r
            existing_rec.recognized_via = source
            existing_rec.review_status = ReviewStatus.APPROVED
            existing_rec.marked_by_user_id = user_id
            existing_rec.updated_at = now_utc
        else:
            rec = AttendanceRecord(
                session_id=session.id,
                student_id=sid,
                status=st_val,
                confidence=100.0,
                recognized_via=source,
                review_status=ReviewStatus.APPROVED,
                od_reason=od_r,
                marked_by_user_id=user_id,
                marked_at=now_utc,
                updated_at=now_utc
            )
            db.add(rec)'''

    new_adv_upsert = '''        if existing_rec:
            old_status = existing_rec.status.value if hasattr(existing_rec.status, "value") else str(existing_rec.status)
            new_status_str = st_val.value if hasattr(st_val, "value") else str(st_val)
            if old_status != new_status_str:
                audit = AttendanceAuditHistory(
                    session_id=session.id,
                    attendance_record_id=existing_rec.id,
                    student_id=sid,
                    action="STATUS_CHANGE",
                    old_status=old_status,
                    new_status=new_status_str,
                    changed_by_user_id=user_id,
                    changed_by_role="CLASS_ADVISOR",
                    timestamp=now_utc
                )
                db.add(audit)
            existing_rec.status = st_val
            existing_rec.od_reason = od_r
            existing_rec.recognized_via = source
            existing_rec.review_status = ReviewStatus.APPROVED
            if not existing_rec.marked_by_user_id:
                existing_rec.marked_by_user_id = user_id
            existing_rec.last_modified_by_user_id = user_id
            existing_rec.updated_at = now_utc
        else:
            new_status_str = st_val.value if hasattr(st_val, "value") else str(st_val)
            rec = AttendanceRecord(
                session_id=session.id,
                student_id=sid,
                status=st_val,
                confidence=100.0,
                recognized_via=source,
                review_status=ReviewStatus.APPROVED,
                od_reason=od_r,
                marked_by_user_id=user_id,
                last_modified_by_user_id=user_id,
                marked_at=now_utc,
                updated_at=now_utc
            )
            db.add(rec)
            db.flush()
            audit = AttendanceAuditHistory(
                session_id=session.id,
                attendance_record_id=rec.id,
                student_id=sid,
                action="INITIAL_SUBMISSION",
                old_status=None,
                new_status=new_status_str,
                changed_by_user_id=user_id,
                changed_by_role="CLASS_ADVISOR",
                timestamp=now_utc
            )
            db.add(audit)

    if not session.submitted_by_faculty_id:
        session.submitted_by_faculty_id = faculty_id
    if not session.first_submitted_at:
        session.first_submitted_at = now_utc
    session.last_modified_by_user_id = user_id
    session.last_modified_at = now_utc'''

    if old_adv_upsert in content:
        content = content.replace(old_adv_upsert, new_adv_upsert)

    # Patch notification call in submit_class_advisor_attendance
    old_adv_notif = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session.id,
            records_data=records,
        )'''

    new_adv_notif = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session.id,
            records_data=records,
            faculty_id=faculty_id,
            acting_user_id=user_id,
        )'''

    if old_adv_notif in content:
        content = content.replace(old_adv_notif, new_adv_notif)

    with open('app/engines/attendance_engine.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("attendance_engine.py successfully patched.")

if __name__ == "__main__":
    patch_all()
