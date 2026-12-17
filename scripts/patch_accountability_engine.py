import sys

def patch():
    with open('app/engines/attendance_engine.py', 'r', encoding='utf-8') as f:
        content = f.read()

    # Normalize newlines for matching
    newline = '\r\n' if '\r\n' in content else '\n'

    if 'AttendanceAuditHistory' not in content:
        content = content.replace(
            'from app.models.attendance import ClassSession, AttendanceRecord, SessionStatus, AttendanceStatus, RecognitionSource, ReviewStatus',
            'from app.models.attendance import ClassSession, AttendanceRecord, AttendanceAuditHistory, SessionStatus, AttendanceStatus, RecognitionSource, ReviewStatus'
        )

    # Manual attendance block
    old_target = """    if existing_record:
        existing_record.status = status_val
        existing_record.recognized_via = RecognitionSource.MANUAL
        existing_record.review_status = ReviewStatus.APPROVED
        existing_record.marked_at = datetime.now(timezone.utc)
        record = existing_record
    else:
        record = AttendanceRecord(
            session_id=session_id,
            student_id=student_id,
            status=status_val,
            confidence=100.0,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            marked_at=datetime.now(timezone.utc)
        )
        db.add(record)

    db.commit()
    db.refresh(record)
    return record"""

    new_replacement = """    faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
    faculty_user_id = faculty.user_id if faculty else None
    now_utc = datetime.now(timezone.utc)

    if existing_record:
        old_status = existing_record.status.value if hasattr(existing_record.status, "value") else str(existing_record.status)
        new_status_str = status_val.value if hasattr(status_val, "value") else str(status_val)
        if old_status != new_status_str:
            audit = AttendanceAuditHistory(
                session_id=session_id,
                attendance_record_id=existing_record.id,
                student_id=student_id,
                action="STATUS_CHANGE",
                old_status=old_status,
                new_status=new_status_str,
                changed_by_user_id=faculty_user_id,
                changed_by_role="FACULTY",
                timestamp=now_utc
            )
            db.add(audit)
        existing_record.status = status_val
        existing_record.recognized_via = RecognitionSource.MANUAL
        existing_record.review_status = ReviewStatus.APPROVED
        existing_record.last_modified_by_user_id = faculty_user_id
        existing_record.updated_at = now_utc
        if not existing_record.marked_by_user_id:
            existing_record.marked_by_user_id = faculty_user_id
        record = existing_record
    else:
        new_status_str = status_val.value if hasattr(status_val, "value") else str(status_val)
        record = AttendanceRecord(
            session_id=session_id,
            student_id=student_id,
            status=status_val,
            confidence=100.0,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            marked_by_user_id=faculty_user_id,
            last_modified_by_user_id=faculty_user_id,
            marked_at=now_utc,
            updated_at=now_utc
        )
        db.add(record)
        db.flush()
        audit = AttendanceAuditHistory(
            session_id=session_id,
            attendance_record_id=record.id,
            student_id=student_id,
            action="INITIAL_SUBMISSION",
            old_status=None,
            new_status=new_status_str,
            changed_by_user_id=faculty_user_id,
            changed_by_role="FACULTY",
            timestamp=now_utc
        )
        db.add(audit)

    if not session.submitted_by_faculty_id:
        session.submitted_by_faculty_id = faculty_id
    if not session.first_submitted_at:
        session.first_submitted_at = now_utc
    session.last_modified_by_user_id = faculty_user_id
    session.last_modified_at = now_utc

    db.commit()
    db.refresh(record)
    return record"""

    # Admin correct block
    old_correct_target = """    if record:
        record.status = new_status
        record.marked_at = datetime.now(timezone.utc)
    else:
        record = AttendanceRecord(
            session_id=session_id,
            student_id=student_id,
            status=new_status,
            confidence=100.0,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            marked_at=datetime.now(timezone.utc)
        )
        db.add(record)

    # Log to AuditLog
    audit_entry = AuditLog(
        user_id=admin_user_id,
        action="ADMIN_ATTENDANCE_CORRECTION",
        details=f"Admin corrected attendance for Session #{session_id}, Student '{student.full_name}' ({student.roll_number}): {old_status_str} -> {new_status.value}. Reason: {reason}"
    )
    db.add(audit_entry)"""

    new_correct_replacement = """    now_utc = datetime.now(timezone.utc)
    if record:
        record.status = new_status
        record.last_modified_by_user_id = admin_user_id
        record.updated_at = now_utc
        if not record.marked_by_user_id:
            record.marked_by_user_id = admin_user_id
    else:
        record = AttendanceRecord(
            session_id=session_id,
            student_id=student_id,
            status=new_status,
            confidence=100.0,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            marked_by_user_id=admin_user_id,
            last_modified_by_user_id=admin_user_id,
            marked_at=now_utc,
            updated_at=now_utc
        )
        db.add(record)
        db.flush()

    # Log to AttendanceAuditHistory
    audit_hist = AttendanceAuditHistory(
        session_id=session_id,
        attendance_record_id=record.id,
        student_id=student_id,
        action="ADMIN_CORRECTION",
        old_status=old_status_str,
        new_status=new_status.value if hasattr(new_status, "value") else str(new_status),
        changed_by_user_id=admin_user_id,
        changed_by_role="ADMIN",
        reason=reason,
        timestamp=now_utc
    )
    db.add(audit_hist)

    session.last_modified_by_user_id = admin_user_id
    session.last_modified_at = now_utc

    # Log to AuditLog
    audit_entry = AuditLog(
        user_id=admin_user_id,
        action="ADMIN_ATTENDANCE_CORRECTION",
        details=f"Admin corrected attendance for Session #{session_id}, Student '{student.full_name}' ({student.roll_number}): {old_status_str} -> {new_status.value}. Reason: {reason}"
    )
    db.add(audit_entry)"""

    # Replace regardless of CRLF or LF
    content = content.replace(old_target.replace('\n', newline), new_replacement.replace('\n', newline))
    content = content.replace(old_correct_target.replace('\n', newline), new_correct_replacement.replace('\n', newline))

    with open('app/engines/attendance_engine.py', 'w', encoding='utf-8') as f:
        f.write(content)

    print("attendance_engine.py updated successfully.")

if __name__ == '__main__':
    patch()
