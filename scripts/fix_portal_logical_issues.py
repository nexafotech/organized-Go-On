import os
import re

def update_principal_export():
    path = "app/services/principal_export_service.py"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    content = content.replace('ws_summary.title = "Class Summary"', 'ws_summary.title = "College Attendance"')

    target = """    for col in ws_summary.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_summary.column_dimensions[col_letter].width = max(max_len + 3, 14)"""

    replacement = """    if not records_q.first():
        ws_summary.merge_cells(f"A{s_row}:I{s_row}")
        emp_cell = ws_summary.cell(row=s_row, column=1, value="No attendance records found for the selected criteria.")
        emp_cell.alignment = Alignment(horizontal="center")
        emp_cell.font = Font(name="Arial", size=10, italic=True)
        s_row += 1

    for col in ws_summary.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws_summary.column_dimensions[col_letter].width = max(max_len + 3, 14)"""

    content_lf = content.replace("\r\n", "\n")
    target_lf = target.replace("\r\n", "\n")
    replacement_lf = replacement.replace("\r\n", "\n")

    if target_lf in content_lf:
        content_lf = content_lf.replace(target_lf, replacement_lf, 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content_lf)
        print("Updated principal_export_service.py")
    else:
        print("Target not found in principal_export_service.py")


def update_hod_export():
    path = "app/services/hod_export_service.py"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    content = content.replace('ws_summary.title = "Report Summary"', 'ws_summary.title = "Department Attendance"')

    target = """    if not data["class_summaries"]:
        ws_summary.merge_cells(f"A{s_row}:H{s_row}")
        ws_summary.cell(row=s_row, column=1, value="No classes matched the selected criteria.").alignment = Alignment(horizontal="center")"""

    replacement = """    if not data["class_summaries"]:
        ws_summary.merge_cells(f"A{s_row}:H{s_row}")
        ws_summary.cell(row=s_row, column=1, value="No classes matched the selected criteria.").alignment = Alignment(horizontal="center")
        s_row += 1

    if not data.get("records") or data.get("total_sessions", 0) == 0:
        ws_summary.merge_cells(f"A{s_row}:H{s_row}")
        emp_cell = ws_summary.cell(row=s_row, column=1, value="No attendance records found for the selected criteria.")
        emp_cell.alignment = Alignment(horizontal="center")
        emp_cell.font = Font(name="Arial", size=10, italic=True)"""

    content_lf = content.replace("\r\n", "\n")
    target_lf = target.replace("\r\n", "\n")
    replacement_lf = replacement.replace("\r\n", "\n")

    if target_lf in content_lf:
        content_lf = content_lf.replace(target_lf, replacement_lf, 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content_lf)
        print("Updated hod_export_service.py")
    else:
        print("Target not found in hod_export_service.py")


def update_notification_service():
    path = "app/services/notification_service.py"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update send_attendance_marking_notifications signature
    old_sig = """    @staticmethod
    def send_attendance_marking_notifications(
        db: Session,
        session_id: int,
        records_data: List[Any],
    ) -> Dict[str, Any]:"""

    new_sig = """    @staticmethod
    def send_attendance_marking_notifications(
        db: Session,
        session_id: int,
        records_data: List[Any],
        faculty_id: Optional[int] = None,
        acting_user_id: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:"""

    content_lf = content.replace("\r\n", "\n")
    old_sig_lf = old_sig.replace("\r\n", "\n")
    new_sig_lf = new_sig.replace("\r\n", "\n")

    if old_sig_lf in content_lf:
        content_lf = content_lf.replace(old_sig_lf, new_sig_lf, 1)
        print("Updated send_attendance_marking_notifications signature")

    # 2. Add dispatch_substitution_created and dispatch_substitution_cancelled if not present
    if "def dispatch_substitution_created" not in content_lf:
        methods_to_add = '''
    @staticmethod
    def dispatch_substitution_created(
        db: Session,
        substitution_ids: Any,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Dispatches in-app notifications and push alerts for newly created faculty substitutions.
        """
        from app.models.hod import FacultySubstitution
        if isinstance(substitution_ids, int):
            ids = [substitution_ids]
        elif isinstance(substitution_ids, (list, tuple, set)):
            ids = list(substitution_ids)
        else:
            ids = []

        if not ids:
            return {"success": True, "recipients_count": 0}

        subs = db.query(FacultySubstitution).filter(FacultySubstitution.id.in_(ids)).all()
        recipients_count = 0
        now_dt = get_kolkata_now()
        date_str = now_dt.strftime("%Y-%m-%d")

        for s in subs:
            # Notify substitute faculty
            if s.substitute_faculty and s.substitute_faculty.user_id:
                sub_user = s.substitute_faculty.user
                if sub_user and sub_user.is_active:
                    subj_name = s.subject.name if s.subject else f"Period {s.period_id}"
                    cls_name = s.class_section.name if s.class_section else "Class"
                    abs_name = s.absent_faculty.full_name if s.absent_faculty else "Faculty"
                    title = "Substitution Duty Assigned"
                    body = f"You are assigned to cover {subj_name} for {cls_name} (Period {s.period_id}) on {s.date} for {abs_name}."
                    extra_data = {
                        "type": "substitution_assigned",
                        "substitution_id": s.id,
                        "date": str(s.date),
                        "period_id": s.period_id,
                        "class_id": s.class_id,
                        "subject_id": s.subject_id,
                        "route": "schedule",
                        "channel_id": NotificationChannel.GO_ON_ADMIN.value,
                    }
                    log = NotificationLog(
                        user_id=sub_user.id,
                        notification_type=NotificationType.ADMIN.value,
                        channel_id=NotificationChannel.GO_ON_ADMIN.value,
                        title=title,
                        body=body,
                        data_payload=json.dumps(extra_data),
                        reference_date=str(s.date) or date_str,
                        status=NotificationDeliveryStatus.STORED.value,
                        created_at=datetime.now(timezone.utc),
                    )
                    db.add(log)
                    recipients_count += 1

            # Notify absent faculty
            if s.absent_faculty and s.absent_faculty.user_id:
                abs_user = s.absent_faculty.user
                if abs_user and abs_user.is_active:
                    subj_name = s.subject.name if s.subject else f"Period {s.period_id}"
                    cls_name = s.class_section.name if s.class_section else "Class"
                    sub_name = s.substitute_faculty.full_name if s.substitute_faculty else "Substitute Faculty"
                    title = "Class Substitution Arranged"
                    body = f"{sub_name} will cover your class {subj_name} ({cls_name}, Period {s.period_id}) on {s.date}."
                    extra_data = {
                        "type": "substitution_covered",
                        "substitution_id": s.id,
                        "date": str(s.date),
                        "period_id": s.period_id,
                        "route": "schedule",
                        "channel_id": NotificationChannel.GO_ON_ADMIN.value,
                    }
                    log = NotificationLog(
                        user_id=abs_user.id,
                        notification_type=NotificationType.ADMIN.value,
                        channel_id=NotificationChannel.GO_ON_ADMIN.value,
                        title=title,
                        body=body,
                        data_payload=json.dumps(extra_data),
                        reference_date=str(s.date) or date_str,
                        status=NotificationDeliveryStatus.STORED.value,
                        created_at=datetime.now(timezone.utc),
                    )
                    db.add(log)
                    recipients_count += 1

        db.commit()
        return {"success": True, "recipients_count": recipients_count}

    @staticmethod
    def dispatch_substitution_cancelled(
        db: Session,
        substitution_id: int,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Dispatches in-app notifications and push alerts when a faculty substitution is cancelled.
        """
        from app.models.hod import FacultySubstitution
        s = db.query(FacultySubstitution).filter(FacultySubstitution.id == substitution_id).first()
        if not s:
            return {"success": False, "message": "Substitution not found", "recipients_count": 0}

        recipients_count = 0
        now_dt = get_kolkata_now()
        date_str = now_dt.strftime("%Y-%m-%d")

        # Notify substitute faculty
        if s.substitute_faculty and s.substitute_faculty.user_id:
            sub_user = s.substitute_faculty.user
            if sub_user and sub_user.is_active:
                subj_name = s.subject.name if s.subject else f"Period {s.period_id}"
                title = "Substitution Duty Cancelled"
                body = f"Your substitute duty for {subj_name} on {s.date} (Period {s.period_id}) has been cancelled."
                extra_data = {
                    "type": "substitution_cancelled",
                    "substitution_id": s.id,
                    "date": str(s.date),
                    "period_id": s.period_id,
                    "route": "schedule",
                    "channel_id": NotificationChannel.GO_ON_ADMIN.value,
                }
                log = NotificationLog(
                    user_id=sub_user.id,
                    notification_type=NotificationType.ADMIN.value,
                    channel_id=NotificationChannel.GO_ON_ADMIN.value,
                    title=title,
                    body=body,
                    data_payload=json.dumps(extra_data),
                    reference_date=str(s.date) or date_str,
                    status=NotificationDeliveryStatus.STORED.value,
                    created_at=datetime.now(timezone.utc),
                )
                db.add(log)
                recipients_count += 1

        # Notify absent faculty
        if s.absent_faculty and s.absent_faculty.user_id:
            abs_user = s.absent_faculty.user
            if abs_user and abs_user.is_active:
                subj_name = s.subject.name if s.subject else f"Period {s.period_id}"
                title = "Substitution Duty Cancelled"
                body = f"The substitute arrangement for your class {subj_name} on {s.date} (Period {s.period_id}) was cancelled."
                extra_data = {
                    "type": "substitution_cancelled",
                    "substitution_id": s.id,
                    "date": str(s.date),
                    "period_id": s.period_id,
                    "route": "schedule",
                    "channel_id": NotificationChannel.GO_ON_ADMIN.value,
                }
                log = NotificationLog(
                    user_id=abs_user.id,
                    notification_type=NotificationType.ADMIN.value,
                    channel_id=NotificationChannel.GO_ON_ADMIN.value,
                    title=title,
                    body=body,
                    data_payload=json.dumps(extra_data),
                    reference_date=str(s.date) or date_str,
                    status=NotificationDeliveryStatus.STORED.value,
                    created_at=datetime.now(timezone.utc),
                )
                db.add(log)
                recipients_count += 1

        db.commit()
        return {"success": True, "recipients_count": recipients_count}
'''
        content_lf += methods_to_add
        print("Added substitution dispatch methods to NotificationService")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content_lf)


def update_attendance_engine():
    path = "app/engines/attendance_engine.py"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    target = """    if existing_session:
        session = existing_session
        session.status = SessionStatus.COMPLETED
        session.end_timestamp = datetime.now(timezone.utc)
        session.submitted_by_faculty_id = faculty_id
        session.last_modified_by_user_id = user_id"""

    replacement = """    if existing_session:
        session = existing_session
        session.status = SessionStatus.COMPLETED
        session.end_timestamp = datetime.now(timezone.utc)
        session.submitted_by_faculty_id = faculty_id
        session.last_modified_by_user_id = user_id
        if sched_faculty_id:
            session.faculty_id = sched_faculty_id"""

    content_lf = content.replace("\r\n", "\n")
    target_lf = target.replace("\r\n", "\n")
    replacement_lf = replacement.replace("\r\n", "\n")

    if target_lf in content_lf:
        content_lf = content_lf.replace(target_lf, replacement_lf, 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content_lf)
        print("Updated attendance_engine.py")
    else:
        print("Target not found in attendance_engine.py")


if __name__ == "__main__":
    update_principal_export()
    update_hod_export()
    update_notification_service()
    update_attendance_engine()
    print("All updates completed successfully!")
