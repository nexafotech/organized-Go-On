import os
import re

def patch_backend():
    # -------------------------------------------------------------------------
    # 1. Patch app/services/notification_service.py
    # -------------------------------------------------------------------------
    path = 'app/services/notification_service.py'
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Update method definition signature
    old_def = '''    def send_attendance_marking_notifications(
        db: Session,
        session_id: int,
        records_data: List[Any],
    ) -> Dict[str, Any]:'''

    new_def = '''    def send_attendance_marking_notifications(
        db: Session,
        session_id: int,
        records_data: List[Any],
        faculty_id: Optional[int] = None,
        acting_user_id: Optional[int] = None,
    ) -> Dict[str, Any]:'''

    if old_def in content:
        content = content.replace(old_def, new_def)

    # Replace the body and title construction in send_attendance_marking_notifications
    old_block = '''        subj_display = (subject.name or subject.code) if subject else "Class"
        period_name = period.name if period else (f"Period {entry.period_id}" if entry else "Period")
        date_str = session.date
        now_utc = datetime.now(timezone.utc)

        sent_count = 0
        skipped_count = 0

        for r in records_data:'''

    new_block = '''        subj_display = (subject.name or subject.code) if subject else "Class"
        period_name = period.name if period else (f"Period {entry.period_id}" if entry else "Period")
        date_str = session.date
        now_utc = datetime.now(timezone.utc)

        # Format date as e.g. "23 Oct 2026"
        formatted_date = date_str
        if date_str:
            try:
                dt_obj = datetime.strptime(date_str.strip(), "%Y-%m-%d")
                formatted_date = f"{dt_obj.day} {dt_obj.strftime('%b %Y')}"
            except Exception:
                formatted_date = date_str

        # Authoritatively resolve marking faculty
        marking_faculty = None
        if faculty_id:
            marking_faculty = db.query(Faculty).filter(Faculty.id == faculty_id).first()
        if not marking_faculty and acting_user_id:
            u_act = db.query(User).filter(User.id == acting_user_id).first()
            if u_act and u_act.faculty_profile:
                marking_faculty = u_act.faculty_profile

        if not marking_faculty and session:
            marking_faculty = session.submitted_by_faculty or session.faculty

        default_faculty_name = marking_faculty.full_name if marking_faculty else "Faculty"

        sent_count = 0
        skipped_count = 0

        for r in records_data:'''

    if old_block in content:
        content = content.replace(old_block, new_block)

    # Replace loop body for notification construction and push
    old_loop_body = '''            if st_val == "PRESENT":
                status_label = "Present"
                body = f"You were marked Present for {subj_display} ({period_name}) on {date_str}."
                is_high = False
            elif st_val == "ABSENT":
                status_label = "Absent"
                body = f"You were marked Absent for {subj_display} ({period_name}) on {date_str}. If this is an error, please contact your faculty/class advisor."
                is_high = True
            elif st_val == "OD":
                status_label = "On-Duty"
                reason_str = f" Reason: {od_r}." if od_r else ""
                body = f"You were marked On-Duty for {subj_display} ({period_name}) on {date_str}.{reason_str}"
                is_high = False

            title = f"Go-On • Attendance: {status_label}"
            data_payload = {
                "type": "attendance",
                "route": "student_attendance",
                "status": st_val,
                "subject": subj_display,
                "period": period_name,
                "date": date_str,
                "period_id": str(period.id) if period else "",
                "timetable_entry_id": str(entry.id) if entry else "",
                "session_id": str(session.id),
            }

            # 1. Dispatch push notification via FCM
            push_res = FCMService.send_push_to_user_devices(
                db=db,
                user_id=user.id,
                title=title,
                body=body,
                data=data_payload,
                channel_id=NotificationChannel.GO_ON_ATTENDANCE.value,
                high_importance=is_high,
            )

            # 2. Determine delivery status
            if not push_res:
                del_status = NotificationDeliveryStatus.STORED.value
                err_note = "No active device registered. Stored in notification history."
            elif any(res.get("simulated", False) for res in push_res):
                del_status = NotificationDeliveryStatus.SIMULATED.value
                err_note = "Simulated push dispatch."
            elif any(res.get("success", False) for res in push_res):
                del_status = NotificationDeliveryStatus.PROVIDER_ACCEPTED.value
                err_note = None
            else:
                del_status = NotificationDeliveryStatus.FAILED.value
                err_note = "Push notification delivery failed for user device(s)."'''

    new_loop_body = '''            # Resolve attendance record and specific marker if available
            att_rec = db.query(AttendanceRecord).filter(
                AttendanceRecord.session_id == session.id,
                AttendanceRecord.student_id == sid
            ).first()

            rec_faculty_name = default_faculty_name
            rec_fac_id = marking_faculty.id if marking_faculty else None
            rec_fac_emp = marking_faculty.employee_id if marking_faculty else None

            if att_rec and att_rec.marked_by_user:
                if att_rec.marked_by_user.faculty_profile:
                    f_prof = att_rec.marked_by_user.faculty_profile
                    rec_faculty_name = f_prof.full_name
                    rec_fac_id = f_prof.id
                    rec_fac_emp = f_prof.employee_id
                elif att_rec.marked_by_user.role == UserRole.ADMIN:
                    rec_faculty_name = f"Admin ({att_rec.marked_by_user.username})"

            if st_val == "PRESENT":
                status_label = "Present"
                body = f"{rec_faculty_name} marked you Present for {subj_display}, {period_name}, on {formatted_date}."
                is_high = False
            elif st_val == "ABSENT":
                status_label = "Absent"
                body = f"{rec_faculty_name} marked you Absent for {subj_display}, {period_name}, on {formatted_date}. If this is an error, please contact your faculty/class advisor."
                is_high = True
            elif st_val == "OD":
                status_label = "On-Duty"
                reason_str = f" Reason: {od_r}." if od_r else ""
                body = f"{rec_faculty_name} marked you On-Duty for {subj_display}, {period_name}, on {formatted_date}.{reason_str}"
                is_high = False

            # Required format: "Attendance Update — <Subject Name>"
            title = f"Attendance Update — {subj_display}"

            data_payload = {
                "type": "attendance",
                "route": "student_attendance",
                "status": st_val,
                "attendance_status": st_val,
                "subject": subj_display,
                "subject_name": subj_display,
                "period": period_name,
                "period_name": period_name,
                "date": date_str,
                "formatted_date": formatted_date,
                "faculty_name": rec_faculty_name,
                "faculty_id": str(rec_fac_id or ""),
                "faculty_employee_id": str(rec_fac_emp or ""),
                "period_id": str(period.id) if period else "",
                "timetable_entry_id": str(entry.id) if entry else "",
                "session_id": str(session.id),
                "attendance_record_id": str(att_rec.id if att_rec else ""),
            }

            # 1. Dispatch push notification via FCM
            push_res = FCMService.send_push_to_user_devices(
                db=db,
                user_id=user.id,
                title=title,
                body=body,
                data=data_payload,
                channel_id=NotificationChannel.GO_ON_ATTENDANCE.value,
                high_importance=is_high,
            )

            # 2. Determine delivery status
            if not push_res:
                del_status = NotificationDeliveryStatus.STORED.value
                err_note = "No active device registered. Stored in notification history."
            elif any(res.get("success", False) for res in push_res):
                del_status = NotificationDeliveryStatus.PROVIDER_ACCEPTED.value
                err_note = None
            elif any(res.get("simulated", False) for res in push_res):
                del_status = NotificationDeliveryStatus.SIMULATED.value
                err_note = "Simulated push dispatch."
            elif any(res.get("status") == "NOT_CONFIGURED" for res in push_res):
                del_status = NotificationDeliveryStatus.STORED.value
                err_note = "Push provider not configured on server. Stored in notification history."
            elif all(res.get("deactivated", False) for res in push_res):
                del_status = NotificationDeliveryStatus.STORED.value
                err_note = "Device token expired/unregistered. Stored in notification history."
            else:
                del_status = NotificationDeliveryStatus.FAILED.value
                err_note = "Push notification delivery failed for user device(s)."'''

    if old_loop_body in content:
        content = content.replace(old_loop_body, new_loop_body)

    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("notification_service.py patched successfully.")

    # -------------------------------------------------------------------------
    # 2. Patch app/api/admin_sessions.py
    # -------------------------------------------------------------------------
    path_admin_sess = 'app/api/admin_sessions.py'
    with open(path_admin_sess, 'r', encoding='utf-8') as f:
        content_as = f.read()

    # Import resolve_attendance_marker and resolve_attendance_modifier
    if 'resolve_attendance_marker' not in content_as:
        content_as = content_as.replace(
            'from app.engines.attendance_engine import get_session_details_with_roster, admin_correct_attendance',
            'from app.engines.attendance_engine import get_session_details_with_roster, admin_correct_attendance, resolve_attendance_marker, resolve_attendance_modifier'
        )

    # Import joinedload if not present
    if 'joinedload' not in content_as:
        content_as = content_as.replace(
            'from sqlalchemy.orm import Session',
            'from sqlalchemy.orm import Session, joinedload'
        )

    # Patch _build_attendance_out
    old_build = '''def _build_attendance_out(rec: AttendanceRecord) -> AttendanceRecordOut:
    sess = rec.session
    tt = sess.timetable_entry if sess else None
    assign = tt.assignment if tt else None
    st = rec.student

    return AttendanceRecordOut(
        id=rec.id,
        session_id=rec.session_id,
        student_id=rec.student_id,
        student_roll=st.roll_number if st else None,
        student_name=st.full_name if st else None,
        class_name=assign.class_section.name if (assign and assign.class_section) else (st.class_section.name if (st and st.class_section) else None),
        subject_code=assign.subject.code if (assign and assign.subject) else None,
        subject_name=assign.subject.name if (assign and assign.subject) else None,
        session_date=sess.date if sess else None,
        status=rec.status.value if hasattr(rec.status, "value") else str(rec.status),
        confidence=rec.confidence,
        recognized_via=rec.recognized_via.value if hasattr(rec.recognized_via, "value") else str(rec.recognized_via),
        review_status=rec.review_status.value if hasattr(rec.review_status, "value") else str(rec.review_status),
        od_reason=rec.od_reason,
        marked_by_name=f"User #{rec.marked_by_user_id}" if rec.marked_by_user_id else None,
        marked_at=rec.marked_at.isoformat() if rec.marked_at else None,
    )'''

    new_build = '''def _build_attendance_out(rec: AttendanceRecord) -> AttendanceRecordOut:
    sess = rec.session
    tt = sess.timetable_entry if sess else None
    assign = tt.assignment if tt else None
    st = rec.student
    marker_name, marker_emp, marker_fid = resolve_attendance_marker(rec, sess)
    modifier_name = resolve_attendance_modifier(rec)

    return AttendanceRecordOut(
        id=rec.id,
        session_id=rec.session_id,
        student_id=rec.student_id,
        student_roll=st.roll_number if st else None,
        student_name=st.full_name if st else None,
        class_name=assign.class_section.name if (assign and assign.class_section) else (st.class_section.name if (st and st.class_section) else None),
        subject_code=assign.subject.code if (assign and assign.subject) else None,
        subject_name=assign.subject.name if (assign and assign.subject) else None,
        session_date=sess.date if sess else None,
        status=rec.status.value if hasattr(rec.status, "value") else str(rec.status),
        confidence=rec.confidence,
        recognized_via=rec.recognized_via.value if hasattr(rec.recognized_via, "value") else str(rec.recognized_via),
        review_status=rec.review_status.value if hasattr(rec.review_status, "value") else str(rec.review_status),
        od_reason=rec.od_reason,
        marked_by_name=marker_name,
        marked_by_employee_id=marker_emp,
        marked_by_faculty_id=marker_fid,
        last_modified_by_name=modifier_name,
        last_modified_at=rec.updated_at.isoformat() if rec.updated_at else None,
        marked_at=rec.marked_at.isoformat() if rec.marked_at else None,
    )'''

    if old_build in content_as:
        content_as = content_as.replace(old_build, new_build)

    # Patch admin_list_attendance query for eager loading
    old_query = 'query = db.query(AttendanceRecord).join(ClassSession, AttendanceRecord.session_id == ClassSession.id)'
    new_query = '''query = (
        db.query(AttendanceRecord)
        .options(
            joinedload(AttendanceRecord.student).joinedload(Student.class_section),
            joinedload(AttendanceRecord.marked_by_user).joinedload(User.faculty_profile),
            joinedload(AttendanceRecord.last_modified_by).joinedload(User.faculty_profile),
            joinedload(AttendanceRecord.session).joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.subject),
            joinedload(AttendanceRecord.session).joinedload(ClassSession.timetable_entry).joinedload(TimetableEntry.assignment).joinedload(FacultyAssignment.class_section),
            joinedload(AttendanceRecord.session).joinedload(ClassSession.submitted_by_faculty),
            joinedload(AttendanceRecord.session).joinedload(ClassSession.faculty),
        )
        .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
    )'''

    if old_query in content_as:
        content_as = content_as.replace(old_query, new_query)

    with open(path_admin_sess, 'w', encoding='utf-8') as f:
        f.write(content_as)
    print("admin_sessions.py patched successfully.")

    # -------------------------------------------------------------------------
    # 3. Patch app/api/faculty_sessions.py
    # -------------------------------------------------------------------------
    path_fac_sess = 'app/api/faculty_sessions.py'
    with open(path_fac_sess, 'r', encoding='utf-8') as f:
        content_fs = f.read()

    # In faculty_mark_attendance
    old_call_1 = '''        try:
            NotificationService.send_attendance_marking_notifications(
                db=db,
                session_id=session_id,
                records_data=[{
                    "student_id": record.student_id,
                    "status": record.status.value if hasattr(record.status, "value") else str(record.status),
                    "od_reason": getattr(record, "od_reason", None),
                }],
            )'''

    new_call_1 = '''        try:
            NotificationService.send_attendance_marking_notifications(
                db=db,
                session_id=session_id,
                records_data=[{
                    "student_id": record.student_id,
                    "status": record.status.value if hasattr(record.status, "value") else str(record.status),
                    "od_reason": getattr(record, "od_reason", None),
                }],
                faculty_id=faculty_id,
                acting_user_id=current_user.id,
            )'''

    if old_call_1 in content_fs:
        content_fs = content_fs.replace(old_call_1, new_call_1)

    # In faculty_mark_attendance OD branch
    old_call_2 = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session_id,
            records_data=[{
                "student_id": record.student_id,
                "status": "OD",
                "od_reason": data.od_reason,
            }],
        )'''

    new_call_2 = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session_id,
            records_data=[{
                "student_id": record.student_id,
                "status": "OD",
                "od_reason": data.od_reason,
            }],
            faculty_id=faculty_id,
            acting_user_id=current_user.id,
        )'''

    if old_call_2 in content_fs:
        content_fs = content_fs.replace(old_call_2, new_call_2)

    # In faculty_mark_od (bulk)
    old_call_3 = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session_id,
            records_data=[{
                "student_id": r["student_id"],
                "status": "OD",
                "od_reason": data.od_reason,
            } for r in results],
        )'''

    new_call_3 = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session_id,
            records_data=[{
                "student_id": r["student_id"],
                "status": "OD",
                "od_reason": data.od_reason,
            } for r in results],
            faculty_id=faculty_id,
            acting_user_id=current_user.id,
        )'''

    if old_call_3 in content_fs:
        content_fs = content_fs.replace(old_call_3, new_call_3)

    with open(path_fac_sess, 'w', encoding='utf-8') as f:
        f.write(content_fs)
    print("faculty_sessions.py patched successfully.")

    # -------------------------------------------------------------------------
    # 4. Patch app/api/faculty_recognition.py
    # -------------------------------------------------------------------------
    path_fac_recog = 'app/api/faculty_recognition.py'
    with open(path_fac_recog, 'r', encoding='utf-8') as f:
        content_fr = f.read()

    old_recog_notif = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session_id,
            records_data=[{
                "student_id": r["student_id"],
                "status": r["status"],
                "od_reason": None,
            } for r in marked_records],
        )'''

    new_recog_notif = '''    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session_id,
            records_data=[{
                "student_id": r["student_id"],
                "status": r["status"],
                "od_reason": None,
            } for r in marked_records],
            faculty_id=faculty_id,
            acting_user_id=current_user.id,
        )'''

    if old_recog_notif in content_fr:
        content_fr = content_fr.replace(old_recog_notif, new_recog_notif)

    with open(path_fac_recog, 'w', encoding='utf-8') as f:
        f.write(content_fr)
    print("faculty_recognition.py patched successfully.")

    # -------------------------------------------------------------------------
    # 5. Patch app/api/admin_faculty_accountability.py
    # -------------------------------------------------------------------------
    path_acc = 'app/api/admin_faculty_accountability.py'
    with open(path_acc, 'r', encoding='utf-8') as f:
        content_acc = f.read()

    # Import resolve_attendance_marker
    if 'resolve_attendance_marker' not in content_acc:
        content_acc = content_acc.replace(
            'from app.models.attendance import (',
            'from app.engines.attendance_engine import resolve_attendance_marker\nfrom app.models.attendance import ('
        )

    # Patch lines in get_faculty_session_detail
    old_join = 'joinedload(ClassSession.attendance_records).joinedload(AttendanceRecord.marked_by_user),'
    new_join = 'joinedload(ClassSession.attendance_records).joinedload(AttendanceRecord.marked_by_user).joinedload(User.faculty_profile),'
    if old_join in content_acc:
        content_acc = content_acc.replace(old_join, new_join)

    old_marked_by_str = 'marked_by_str = rec.marked_by_user.username if rec.marked_by_user else (actual_fac.full_name if actual_fac else "System")'
    new_marked_by_str = '''marker_name, _, _ = resolve_attendance_marker(rec, sess)
            marked_by_str = marker_name'''
    if old_marked_by_str in content_acc:
        content_acc = content_acc.replace(old_marked_by_str, new_marked_by_str)

    with open(path_acc, 'w', encoding='utf-8') as f:
        f.write(content_acc)
    print("admin_faculty_accountability.py patched successfully.")

    # -------------------------------------------------------------------------
    # 6. Patch app/api/hod.py
    # -------------------------------------------------------------------------
    path_hod = 'app/api/hod.py'
    with open(path_hod, 'r', encoding='utf-8') as f:
        content_hod = f.read()

    if 'resolve_attendance_marker' not in content_hod:
        content_hod = content_hod.replace(
            'from app.models.attendance import (',
            'from app.engines.attendance_engine import resolve_attendance_marker, resolve_attendance_modifier\nfrom app.models.attendance import ('
        )

    old_hod_recent = '''    recent_attendance = [{
        "date": sess.date,
        "status": r.status.value if hasattr(r.status, "value") else str(r.status),
        "marked_at": r.marked_at.isoformat() if r.marked_at else None,
        "od_reason": r.od_reason,
    } for r, sess in recs[:15]]'''

    new_hod_recent = '''    recent_attendance = [{
        "date": sess.date,
        "status": r.status.value if hasattr(r.status, "value") else str(r.status),
        "marked_at": r.marked_at.isoformat() if r.marked_at else None,
        "od_reason": r.od_reason,
        "marked_by": resolve_attendance_marker(r, sess)[0],
        "last_modified_by": resolve_attendance_modifier(r),
        "period": sess.timetable_entry.period.name if (sess.timetable_entry and sess.timetable_entry.period) else "—",
        "subject": sess.timetable_entry.assignment.subject.name if (sess.timetable_entry and sess.timetable_entry.assignment and sess.timetable_entry.assignment.subject) else "—",
    } for r, sess in recs[:15]]'''

    if old_hod_recent in content_hod:
        content_hod = content_hod.replace(old_hod_recent, new_hod_recent)

    with open(path_hod, 'w', encoding='utf-8') as f:
        f.write(content_hod)
    print("hod.py patched successfully.")

    # -------------------------------------------------------------------------
    # 7. Patch app/api/notifications.py
    # -------------------------------------------------------------------------
    path_notif = 'app/api/notifications.py'
    with open(path_notif, 'r', encoding='utf-8') as f:
        content_notif = f.read()

    if 'joinedload' not in content_notif:
        content_notif = content_notif.replace(
            'from sqlalchemy.orm import Session',
            'from sqlalchemy.orm import Session, joinedload'
        )

    # Patch /admin/notifications/logs to populate recipient_name, recipient_role, recipient_identifier
    old_logs_ep = '''@admin_router.get("/logs", response_model=List[NotificationLogOut])
def get_notification_logs(
    notification_type: Optional[str] = None,
    limit: int = 100,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    query = db.query(NotificationLog)
    if notification_type:
        query = query.filter(NotificationLog.notification_type == notification_type)
    return query.order_by(NotificationLog.created_at.desc()).limit(limit).all()'''

    new_logs_ep = '''@admin_router.get("/logs", response_model=List[NotificationLogOut])
def get_notification_logs(
    notification_type: Optional[str] = None,
    limit: int = 100,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    query = db.query(NotificationLog).options(
        joinedload(NotificationLog.user).joinedload(User.faculty_profile),
        joinedload(NotificationLog.user).joinedload(User.student_profile),
    )
    if notification_type:
        query = query.filter(NotificationLog.notification_type == notification_type)
    raw_logs = query.order_by(NotificationLog.created_at.desc()).limit(limit).all()

    result = []
    for l in raw_logs:
        rec_name = None
        rec_role = None
        rec_id = None
        if l.user:
            rec_role = l.user.role.value if hasattr(l.user.role, "value") else str(l.user.role)
            if l.user.faculty_profile:
                rec_name = l.user.faculty_profile.full_name
                rec_id = l.user.faculty_profile.employee_id
            elif l.user.student_profile:
                rec_name = l.user.student_profile.full_name
                rec_id = l.user.student_profile.roll_number
            else:
                rec_name = l.user.username
        else:
            rec_name = f"User #{l.user_id}"

        item = NotificationLogOut(
            id=l.id,
            user_id=l.user_id,
            recipient_name=rec_name,
            recipient_role=rec_role,
            recipient_identifier=rec_id,
            notification_type=l.notification_type,
            channel_id=l.channel_id,
            title=l.title,
            body=l.body,
            data_payload=l.data_payload,
            reference_date=l.reference_date,
            period_id=l.period_id,
            timetable_entry_id=l.timetable_entry_id,
            status=l.status,
            error_message=l.error_message,
            is_read=l.is_read,
            read_at=l.read_at,
            is_pinned=l.is_pinned,
            pinned_at=l.pinned_at,
            is_deleted=l.is_deleted,
            deleted_at=l.deleted_at,
            created_at=l.created_at,
        )
        result.append(item)
    return result'''

    if old_logs_ep in content_notif:
        content_notif = content_notif.replace(old_logs_ep, new_logs_ep)

    # Patch mark_notification_read to confirm delivery status
    old_mark_read = '''    log.is_read = True
    log.read_at = datetime.now(timezone.utc)
    db.commit()'''

    new_mark_read = '''    log.is_read = True
    log.read_at = datetime.now(timezone.utc)
    if log.status in [
        NotificationDeliveryStatus.SENT.value,
        NotificationDeliveryStatus.PROVIDER_ACCEPTED.value,
        NotificationDeliveryStatus.STORED.value,
    ]:
        log.status = NotificationDeliveryStatus.DELIVERY_CONFIRMED.value
    db.commit()'''

    if old_mark_read in content_notif:
        content_notif = content_notif.replace(old_mark_read, new_mark_read)

    with open(path_notif, 'w', encoding='utf-8') as f:
        f.write(content_notif)
    print("notifications.py patched successfully.")

    # -------------------------------------------------------------------------
    # 8. Patch app/services/admin_export_service.py
    # -------------------------------------------------------------------------
    path_export = 'app/services/admin_export_service.py'
    with open(path_export, 'r', encoding='utf-8') as f:
        content_exp = f.read()

    if 'resolve_attendance_marker' not in content_exp:
        content_exp = content_exp.replace(
            'from app.models.attendance import (',
            'from app.engines.attendance_engine import resolve_attendance_marker\nfrom app.models.attendance import ('
        )

    old_exp_headers = '''    headers = [
        "Date", "Roll Number", "Student Name", "Class Section",
        "Subject", "Period", "Status", "Confidence", "Marked Via", "Marked At"
    ]'''

    new_exp_headers = '''    headers = [
        "Date", "Roll Number", "Student Name", "Class Section",
        "Subject", "Period", "Status", "Confidence", "Marked Via", "Marked By", "Marked At"
    ]'''

    if old_exp_headers in content_exp:
        content_exp = content_exp.replace(old_exp_headers, new_exp_headers)

    old_exp_row = '''        rows.append([
            _format_dt(sess.date if sess else None, False),
            stu.roll_number or "—",
            stu.full_name or "—",
            cls.name if cls else "—",
            subj_str,
            period_str,
            status_disp,
            conf_str,
            rec.recognized_via or "MANUAL",
            marked_str
        ])'''

    new_exp_row = '''        marker_name, _, _ = resolve_attendance_marker(rec, sess, db)
        rows.append([
            _format_dt(sess.date if sess else None, False),
            stu.roll_number or "—",
            stu.full_name or "—",
            cls.name if cls else "—",
            subj_str,
            period_str,
            status_disp,
            conf_str,
            rec.recognized_via or "MANUAL",
            marker_name,
            marked_str
        ])'''

    if old_exp_row in content_exp:
        content_exp = content_exp.replace(old_exp_row, new_exp_row)

    # Patch alignments list to match 11 columns
    old_align = 'alignments=["center", "left", "left", "left", "left", "center", "center", "center", "center", "center"],'
    new_align = 'alignments=["center", "left", "left", "left", "left", "center", "center", "center", "center", "left", "center"],'
    if old_align in content_exp:
        content_exp = content_exp.replace(old_align, new_align)

    # Patch user_map in admin_export_service
    old_user_map = 'user_map = {u.id: u.username for u in db.query(User).all()}'
    new_user_map = '''user_map = {}
    for u in db.query(User).all():
        if u.faculty_profile and u.faculty_profile.full_name:
            user_map[u.id] = f"{u.faculty_profile.full_name} ({u.faculty_profile.employee_id})"
        elif u.student_profile and u.student_profile.full_name:
            user_map[u.id] = f"{u.student_profile.full_name} ({u.student_profile.roll_number})"
        else:
            user_map[u.id] = u.username'''
    if old_user_map in content_exp:
        content_exp = content_exp.replace(old_user_map, new_user_map)

    with open(path_export, 'w', encoding='utf-8') as f:
        f.write(content_exp)
    print("admin_export_service.py patched successfully.")

    # -------------------------------------------------------------------------
    # 9. Patch app/static/js/admin_app.js
    # -------------------------------------------------------------------------
    path_js = 'app/static/js/admin_app.js'
    with open(path_js, 'r', encoding='utf-8') as f:
        content_js = f.read()

    # Attendance table marked by
    old_js_col = '<td><small class="text-muted">${escapeHtml(r.marked_by_name || \'System\')}</small></td>'
    new_js_col = '''<td>
                    <small class="text-muted"><strong>${escapeHtml(r.marked_by_name || 'Unknown historical marker')}</strong></small>
                    ${r.last_modified_by_name && r.last_modified_by_name !== r.marked_by_name ? `
                        <br><small class="text-xs text-muted" title="Edited by ${escapeHtml(r.last_modified_by_name)} on ${r.last_modified_at || ''}"><i class="fa-solid fa-pen mr-1"></i>Edited by ${escapeHtml(r.last_modified_by_name)}</small>
                    ` : ''}
                </td>'''

    if old_js_col in content_js:
        content_js = content_js.replace(old_js_col, new_js_col)

    # Notification delivery logs table recipient column
    old_js_notif_col = '<td>User #${l.user_id}</td>'
    new_js_notif_col = '''<td>
                        <strong>${escapeHtml(l.recipient_name || `User #${l.user_id}`)}</strong>
                        ${l.recipient_identifier ? `<br><small class="text-muted">${escapeHtml(l.recipient_identifier)}</small>` : ''}
                        ${l.recipient_role ? `<span class="badge badge-light ml-1">${escapeHtml(l.recipient_role)}</span>` : ''}
                    </td>'''

    if old_js_notif_col in content_js:
        content_js = content_js.replace(old_js_notif_col, new_js_notif_col)

    with open(path_js, 'w', encoding='utf-8') as f:
        f.write(content_js)
    print("admin_app.js patched successfully.")

if __name__ == "__main__":
    patch_backend()
