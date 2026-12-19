def patch():
    with open('app/api/faculty_sessions.py', 'r', encoding='utf-8') as f:
        content = f.read()

    newline = '\r\n' if '\r\n' in content else '\n'

    if 'AttendanceAuditHistory' not in content:
        content = content.replace(
            'from app.models.attendance import AttendanceStatus, AttendanceRecord, RecognitionSource, ClassSession, SessionStatus',
            'from app.models.attendance import AttendanceStatus, AttendanceRecord, AttendanceAuditHistory, RecognitionSource, ClassSession, SessionStatus'
        )

    # 1. Single OD mark in faculty_mark_attendance
    old_single_od = """    if existing:
        existing.status = AttendanceStatus.OD
        existing.od_reason = data.od_reason
        existing.recognized_via = RecognitionSource.OD_OVERRIDE
        existing.marked_by_user_id = current_user.id
        record = existing
    else:
        record = AttendanceRecord(
            session_id=session_id,
            student_id=data.student_id,
            status=AttendanceStatus.OD,
            od_reason=data.od_reason,
            recognized_via=RecognitionSource.OD_OVERRIDE,
            marked_by_user_id=current_user.id,
        )
        db.add(record)

    _add_audit(db, current_user.id, "MARK_OD",
               f"Faculty {faculty_id} marked OD for student {data.student_id} in session {session_id}")
    db.commit()"""

    new_single_od = """    now_utc = datetime.now(timezone.utc)
    if existing:
        old_status = existing.status.value if hasattr(existing.status, "value") else str(existing.status)
        existing.status = AttendanceStatus.OD
        existing.od_reason = data.od_reason
        existing.recognized_via = RecognitionSource.OD_OVERRIDE
        existing.last_modified_by_user_id = current_user.id
        existing.updated_at = now_utc
        if not existing.marked_by_user_id:
            existing.marked_by_user_id = current_user.id
        record = existing
        audit_hist = AttendanceAuditHistory(
            session_id=session_id,
            attendance_record_id=existing.id,
            student_id=data.student_id,
            action="STATUS_CHANGE",
            old_status=old_status,
            new_status="OD",
            changed_by_user_id=current_user.id,
            changed_by_role="FACULTY",
            reason=data.od_reason,
            timestamp=now_utc
        )
        db.add(audit_hist)
    else:
        record = AttendanceRecord(
            session_id=session_id,
            student_id=data.student_id,
            status=AttendanceStatus.OD,
            od_reason=data.od_reason,
            recognized_via=RecognitionSource.OD_OVERRIDE,
            marked_by_user_id=current_user.id,
            last_modified_by_user_id=current_user.id,
            marked_at=now_utc,
            updated_at=now_utc
        )
        db.add(record)
        db.flush()
        audit_hist = AttendanceAuditHistory(
            session_id=session_id,
            attendance_record_id=record.id,
            student_id=data.student_id,
            action="INITIAL_SUBMISSION",
            old_status=None,
            new_status="OD",
            changed_by_user_id=current_user.id,
            changed_by_role="FACULTY",
            reason=data.od_reason,
            timestamp=now_utc
        )
        db.add(audit_hist)

    if not session.submitted_by_faculty_id:
        session.submitted_by_faculty_id = faculty_id
    if not session.first_submitted_at:
        session.first_submitted_at = now_utc
    session.last_modified_by_user_id = current_user.id
    session.last_modified_at = now_utc

    _add_audit(db, current_user.id, "MARK_OD",
               f"Faculty {faculty_id} marked OD for student {data.student_id} in session {session_id}")
    db.commit()"""

    content = content.replace(old_single_od.replace('\n', newline), new_single_od.replace('\n', newline))

    # 2. Bulk OD mark in faculty_mark_od
    old_bulk_od = """        if existing:
            existing.status = AttendanceStatus.OD
            existing.od_reason = data.od_reason
            existing.recognized_via = RecognitionSource.OD_OVERRIDE
            existing.marked_by_user_id = current_user.id
            record = existing
        else:
            record = AttendanceRecord(
                session_id=session_id,
                student_id=student_id,
                status=AttendanceStatus.OD,
                od_reason=data.od_reason,
                recognized_via=RecognitionSource.OD_OVERRIDE,
                marked_by_user_id=current_user.id,
            )
            db.add(record)

        results.append({
            "student_id": student_id,
            "status": "OD",
            "od_reason": data.od_reason,
        })

    _add_audit(db, current_user.id, "MARK_BULK_OD",
               f"Faculty {faculty_id} marked OD for {len(data.student_ids)} students in session {session_id}. Reason: {data.od_reason}")
    db.commit()"""

    new_bulk_od = """        now_utc = datetime.now(timezone.utc)
        if existing:
            old_status = existing.status.value if hasattr(existing.status, "value") else str(existing.status)
            existing.status = AttendanceStatus.OD
            existing.od_reason = data.od_reason
            existing.recognized_via = RecognitionSource.OD_OVERRIDE
            existing.last_modified_by_user_id = current_user.id
            existing.updated_at = now_utc
            if not existing.marked_by_user_id:
                existing.marked_by_user_id = current_user.id
            record = existing
            audit_hist = AttendanceAuditHistory(
                session_id=session_id,
                attendance_record_id=existing.id,
                student_id=student_id,
                action="STATUS_CHANGE",
                old_status=old_status,
                new_status="OD",
                changed_by_user_id=current_user.id,
                changed_by_role="FACULTY",
                reason=data.od_reason,
                timestamp=now_utc
            )
            db.add(audit_hist)
        else:
            record = AttendanceRecord(
                session_id=session_id,
                student_id=student_id,
                status=AttendanceStatus.OD,
                od_reason=data.od_reason,
                recognized_via=RecognitionSource.OD_OVERRIDE,
                marked_by_user_id=current_user.id,
                last_modified_by_user_id=current_user.id,
                marked_at=now_utc,
                updated_at=now_utc
            )
            db.add(record)
            db.flush()
            audit_hist = AttendanceAuditHistory(
                session_id=session_id,
                attendance_record_id=record.id,
                student_id=student_id,
                action="INITIAL_SUBMISSION",
                old_status=None,
                new_status="OD",
                changed_by_user_id=current_user.id,
                changed_by_role="FACULTY",
                reason=data.od_reason,
                timestamp=now_utc
            )
            db.add(audit_hist)

        results.append({
            "student_id": student_id,
            "status": "OD",
            "od_reason": data.od_reason,
        })

    if not session.submitted_by_faculty_id:
        session.submitted_by_faculty_id = faculty_id
    if not session.first_submitted_at:
        session.first_submitted_at = datetime.now(timezone.utc)
    session.last_modified_by_user_id = current_user.id
    session.last_modified_at = datetime.now(timezone.utc)

    _add_audit(db, current_user.id, "MARK_BULK_OD",
               f"Faculty {faculty_id} marked OD for {len(data.student_ids)} students in session {session_id}. Reason: {data.od_reason}")
    db.commit()"""

    content = content.replace(old_bulk_od.replace('\n', newline), new_bulk_od.replace('\n', newline))

    with open('app/api/faculty_sessions.py', 'w', encoding='utf-8') as f:
        f.write(content)

    print("faculty_sessions.py patched successfully.")

if __name__ == '__main__':
    patch()
