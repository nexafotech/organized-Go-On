import os, sys

ADMIN_PY = os.path.abspath("app/api/admin.py")

with open(ADMIN_PY, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update start_support_session
old_start_block = """    # 3. Security checks on target
    if target_user.role == UserRole.ADMIN:
        raise HTTPException(status_code=400, detail="Admin accounts cannot be targeted for support mode.")
    if not target_user.is_active:
        raise HTTPException(status_code=400, detail="Cannot start support session for a disabled account.")

    # 4. Session generation (15 minutes default)
    session_uid = f"supp_{uuid.uuid4().hex}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=data.duration_minutes or 15)

    support_sess = AdminSupportSession(
        session_id=session_uid,
        admin_user_id=current_user.id,
        target_user_id=target_user.id,
        target_role=target_user.role.value,
        read_only=data.read_only,
        reason=data.reason,
        expires_at=expires_at,
        is_active=True
    )
    db.add(support_sess)
    db.flush()

    _add_audit(
        db,
        current_user.id,
        "START_ADMIN_SUPPORT",
        f"Admin started support session for {target_name} ({target_user.role.value}, User ID {target_user.id}). Reason: {data.reason or 'N/A'}"
    )
    db.commit()
    db.refresh(support_sess)

    secs = max(0, int((expires_at - datetime.now(timezone.utc)).total_seconds()))

    return SupportSessionOut(
        session_id=support_sess.session_id,
        admin_user_id=support_sess.admin_user_id,
        target_user_id=support_sess.target_user_id,
        target_role=support_sess.target_role,
        target_name=target_name,
        target_identifier=target_identifier,
        read_only=support_sess.read_only,
        reason=support_sess.reason,
        created_at=support_sess.created_at,
        expires_at=support_sess.expires_at,
        is_active=support_sess.is_active,
        seconds_remaining=secs
    )"""

new_start_block = """    # 3. Security checks on target
    if target_user.role == UserRole.ADMIN:
        raise HTTPException(status_code=400, detail="Admin accounts cannot be targeted for support mode.")
    if not target_user.is_active:
        raise HTTPException(status_code=400, detail="Cannot start support session for a disabled account.")

    # Prevent duplicate active sessions: deactivate previous active sessions for this admin & target
    now = datetime.now(timezone.utc)
    prev_sessions = db.query(AdminSupportSession).filter(
        AdminSupportSession.admin_user_id == current_user.id,
        AdminSupportSession.target_user_id == target_user.id,
        AdminSupportSession.is_active == True
    ).all()
    for prev in prev_sessions:
        prev.is_active = False
        prev.ended_at = now

    # 4. Session generation (15 minutes default)
    session_uid = f"supp_{uuid.uuid4().hex}"
    expires_at = now + timedelta(minutes=data.duration_minutes or 15)

    support_sess = AdminSupportSession(
        session_id=session_uid,
        admin_user_id=current_user.id,
        target_user_id=target_user.id,
        target_role=target_user.role.value,
        read_only=data.read_only,
        reason=data.reason,
        created_at=now,
        expires_at=expires_at,
        is_active=True
    )
    db.add(support_sess)
    db.flush()

    _add_audit(
        db,
        current_user.id,
        "START_ADMIN_SUPPORT",
        f"Admin started support session {session_uid} for {target_name} ({target_user.role.value}, User ID {target_user.id}, Roll/ID: {target_identifier}). Reason: {data.reason or 'N/A'}"
    )
    db.commit()
    db.refresh(support_sess)

    created_at_utc = normalize_utc_datetime(support_sess.created_at)
    expires_at_utc = normalize_utc_datetime(support_sess.expires_at)
    secs = max(0, int((expires_at_utc - datetime.now(timezone.utc)).total_seconds()))

    return SupportSessionOut(
        session_id=support_sess.session_id,
        admin_user_id=support_sess.admin_user_id,
        target_user_id=support_sess.target_user_id,
        target_role=support_sess.target_role,
        target_name=target_name,
        target_identifier=target_identifier,
        read_only=support_sess.read_only,
        reason=support_sess.reason,
        created_at=created_at_utc,
        expires_at=expires_at_utc,
        is_active=support_sess.is_active,
        seconds_remaining=secs
    )"""

# Normalize CRLF for match
content_normalized = content.replace("\r\n", "\n")
old_start_normalized = old_start_block.replace("\r\n", "\n")
assert old_start_normalized in content_normalized, "old_start_block not found in admin.py!"
content_normalized = content_normalized.replace(old_start_normalized, new_start_block.replace("\r\n", "\n"))

# 2. Update get_support_session
old_get_block = """    return SupportSessionOut(
        session_id=sess.session_id,
        admin_user_id=sess.admin_user_id,
        target_user_id=sess.target_user_id,
        target_role=sess.target_role,
        target_name=target_name,
        target_identifier=target_identifier,
        read_only=sess.read_only,
        reason=sess.reason,
        created_at=sess.created_at,
        expires_at=sess.expires_at,
        is_active=sess.is_active and not is_expired,
        seconds_remaining=secs
    )"""

new_get_block = """    created_at_utc = normalize_utc_datetime(sess.created_at)
    expires_at_utc = normalize_utc_datetime(sess.expires_at)

    return SupportSessionOut(
        session_id=sess.session_id,
        admin_user_id=sess.admin_user_id,
        target_user_id=sess.target_user_id,
        target_role=sess.target_role,
        target_name=target_name,
        target_identifier=target_identifier,
        read_only=sess.read_only,
        reason=sess.reason,
        created_at=created_at_utc,
        expires_at=expires_at_utc,
        is_active=sess.is_active and not is_expired,
        seconds_remaining=secs
    )"""

old_get_normalized = old_get_block.replace("\r\n", "\n")
assert old_get_normalized in content_normalized, "old_get_block not found in admin.py!"
content_normalized = content_normalized.replace(old_get_normalized, new_get_block.replace("\r\n", "\n"))

# 3. Update inspect_support_target with attendance summary
old_inspect_student = """        return {
            "role": "STUDENT",
            "student_id": st.id,
            "roll_number": st.roll_number,
            "full_name": st.full_name,
            "class_name": class_name,
            "email": st.email,
            "phone": st.phone,
            "timetable_count": len(timetable),
            "timetable": timetable,
            "is_active": st.is_active,
            "read_only": sess.read_only
        }"""

new_inspect_student = """        total_att = db.query(AttendanceRecord).filter(AttendanceRecord.student_id == st.id).count()
        present_att = db.query(AttendanceRecord).filter(
            AttendanceRecord.student_id == st.id,
            AttendanceRecord.status.in_(["PRESENT", "LATE"])
        ).count()
        att_pct = round((present_att / total_att * 100), 1) if total_att > 0 else 0.0

        return {
            "role": "STUDENT",
            "student_id": st.id,
            "roll_number": st.roll_number,
            "full_name": st.full_name,
            "class_name": class_name,
            "email": st.email,
            "phone": st.phone,
            "attendance": {
                "total": total_att,
                "present": present_att,
                "percentage": att_pct
            },
            "timetable_count": len(timetable),
            "timetable": timetable,
            "is_active": st.is_active,
            "read_only": sess.read_only
        }"""

old_inspect_normalized = old_inspect_student.replace("\r\n", "\n")
assert old_inspect_normalized in content_normalized, "old_inspect_student not found in admin.py!"
content_normalized = content_normalized.replace(old_inspect_normalized, new_inspect_student.replace("\r\n", "\n"))

# 4. Enforce read-only in perform_support_action
old_action_block = """    if not sess.is_active or (sess_exp and now > sess_exp):
        raise HTTPException(status_code=400, detail="Support session is expired or inactive")

    if not data.reason or len(data.reason.strip()) < 3:"""

new_action_block = """    if not sess.is_active or (sess_exp and now > sess_exp):
        raise HTTPException(status_code=400, detail="Support session is expired or inactive")

    if sess.read_only:
        raise HTTPException(
            status_code=403,
            detail="Read-only support session: modifications and write operations are strictly prohibited."
        )

    if not data.reason or len(data.reason.strip()) < 3:"""

old_action_normalized = old_action_block.replace("\r\n", "\n")
assert old_action_normalized in content_normalized, "old_action_block not found in admin.py!"
content_normalized = content_normalized.replace(old_action_normalized, new_action_block.replace("\r\n", "\n"))

# Save back with CRLF
with open(ADMIN_PY, "w", encoding="utf-8", newline="\r\n") as f:
    f.write(content_normalized)

print("Successfully patched app/api/admin.py!")
