def patch():
    with open('app/api/admin_sessions.py', 'r', encoding='utf-8') as f:
        content = f.read()

    newline = '\r\n' if '\r\n' in content else '\n'

    if 'AttendanceAuditHistory' not in content:
        content = content.replace(
            'from app.models.attendance import (\n    ClassSession, AttendanceRecord, AttendanceStatus, SessionStatus,\n    RecognitionSource, ReviewStatus\n)'.replace('\n', newline),
            'from app.models.attendance import (\n    ClassSession, AttendanceRecord, AttendanceAuditHistory, AttendanceStatus, SessionStatus,\n    RecognitionSource, ReviewStatus\n)'.replace('\n', newline)
        )

    # Manual create attendance
    old_manual_create = """    if existing:
        old_status = existing.status.value
        status_changed = (old_status != status_enum.value)
        existing.status = status_enum
        existing.recognized_via = RecognitionSource.MANUAL
        existing.review_status = ReviewStatus.APPROVED
        existing.od_reason = data.od_reason
        existing.marked_by_user_id = current_user.id
        existing.marked_at = datetime.now(timezone.utc)
        record = existing
        audit_msg = f"Updated attendance for student #{st.id} ({st.roll_number}) in session #{sess.id}: {old_status} -> {status_enum.value}"
    else:
        old_status = None
        status_changed = True
        record = AttendanceRecord(
            session_id=data.session_id,
            student_id=data.student_id,
            status=status_enum,
            confidence=100.0,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            od_reason=data.od_reason,
            marked_by_user_id=current_user.id,
            marked_at=datetime.now(timezone.utc)
        )
        db.add(record)
        audit_msg = f"Manually added attendance ({status_enum.value}) for student #{st.id} ({st.roll_number}) in session #{sess.id}"

    db.flush()
    audit = AuditLog(
        user_id=current_user.id,
        action="ATTENDANCE_MANUAL_ADDED",
        target=st.roll_number,
        details=audit_msg
    )
    db.add(audit)
    db.commit()"""

    new_manual_create = """    now_utc = datetime.now(timezone.utc)
    if existing:
        old_status = existing.status.value
        status_changed = (old_status != status_enum.value)
        existing.status = status_enum
        existing.recognized_via = RecognitionSource.MANUAL
        existing.review_status = ReviewStatus.APPROVED
        existing.od_reason = data.od_reason
        existing.last_modified_by_user_id = current_user.id
        existing.updated_at = now_utc
        if not existing.marked_by_user_id:
            existing.marked_by_user_id = current_user.id
        record = existing
        audit_msg = f"Updated attendance for student #{st.id} ({st.roll_number}) in session #{sess.id}: {old_status} -> {status_enum.value}"
    else:
        old_status = None
        status_changed = True
        record = AttendanceRecord(
            session_id=data.session_id,
            student_id=data.student_id,
            status=status_enum,
            confidence=100.0,
            recognized_via=RecognitionSource.MANUAL,
            review_status=ReviewStatus.APPROVED,
            od_reason=data.od_reason,
            marked_by_user_id=current_user.id,
            last_modified_by_user_id=current_user.id,
            marked_at=now_utc,
            updated_at=now_utc
        )
        db.add(record)
        audit_msg = f"Manually added attendance ({status_enum.value}) for student #{st.id} ({st.roll_number}) in session #{sess.id}"

    db.flush()
    audit_hist = AttendanceAuditHistory(
        session_id=data.session_id,
        attendance_record_id=record.id,
        student_id=data.student_id,
        action="ADMIN_CORRECTION" if old_status else "INITIAL_SUBMISSION",
        old_status=old_status,
        new_status=status_enum.value,
        changed_by_user_id=current_user.id,
        changed_by_role="ADMIN",
        reason=f"Admin manual update ({status_enum.value})",
        timestamp=now_utc
    )
    db.add(audit_hist)
    sess.last_modified_by_user_id = current_user.id
    sess.last_modified_at = now_utc

    audit = AuditLog(
        user_id=current_user.id,
        action="ATTENDANCE_MANUAL_ADDED",
        target=st.roll_number,
        details=audit_msg
    )
    db.add(audit)
    db.commit()"""

    content = content.replace(old_manual_create.replace('\n', newline), new_manual_create.replace('\n', newline))

    # Update attendance
    old_update = """    rec.status = new_st
    if data.review_status:
        try:
            rec.review_status = ReviewStatus(data.review_status.upper())
        except ValueError:
            pass
    if data.od_reason is not None:
        rec.od_reason = data.od_reason

    rec.marked_by_user_id = current_user.id
    rec.marked_at = datetime.now(timezone.utc)

    st_roll = rec.student.roll_number if rec.student else f"Student #{rec.student_id}"
    audit = AuditLog(
        user_id=current_user.id,
        action="ATTENDANCE_CORRECTED",
        target=st_roll,
        details=f"Corrected attendance record #{record_id} ({st_roll}) in session #{rec.session_id}: {old_st} -> {new_st.value}"
    )
    db.add(audit)
    db.commit()"""

    new_update = """    now_utc = datetime.now(timezone.utc)
    rec.status = new_st
    if data.review_status:
        try:
            rec.review_status = ReviewStatus(data.review_status.upper())
        except ValueError:
            pass
    if data.od_reason is not None:
        rec.od_reason = data.od_reason

    rec.last_modified_by_user_id = current_user.id
    rec.updated_at = now_utc
    if not rec.marked_by_user_id:
        rec.marked_by_user_id = current_user.id

    if rec.session:
        rec.session.last_modified_by_user_id = current_user.id
        rec.session.last_modified_at = now_utc

    st_roll = rec.student.roll_number if rec.student else f"Student #{rec.student_id}"
    audit_hist = AttendanceAuditHistory(
        session_id=rec.session_id,
        attendance_record_id=rec.id,
        student_id=rec.student_id,
        action="ADMIN_CORRECTION",
        old_status=old_st,
        new_status=new_st.value,
        changed_by_user_id=current_user.id,
        changed_by_role="ADMIN",
        reason=f"Admin corrected record #{record_id}: {old_st} -> {new_st.value}",
        timestamp=now_utc
    )
    db.add(audit_hist)

    audit = AuditLog(
        user_id=current_user.id,
        action="ATTENDANCE_CORRECTED",
        target=st_roll,
        details=f"Corrected attendance record #{record_id} ({st_roll}) in session #{rec.session_id}: {old_st} -> {new_st.value}"
    )
    db.add(audit)
    db.commit()"""

    content = content.replace(old_update.replace('\n', newline), new_update.replace('\n', newline))

    with open('app/api/admin_sessions.py', 'w', encoding='utf-8') as f:
        f.write(content)

    print("admin_sessions.py patched successfully.")

if __name__ == '__main__':
    patch()
