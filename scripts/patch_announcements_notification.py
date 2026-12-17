import os
import sys

def patch_notification_service():
    path = os.path.join("app", "services", "notification_service.py")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Update _dispatch_notification_to_recipients signature
    old_sig = """    def _dispatch_notification_to_recipients(
        db: Session,
        admin_user: Optional[User],
        audience: str,
        target_type: str,
        target_id: Optional[str],
        title: str,
        body: str,
        channel: str = "GO_ON_ADMIN",
        priority: str = "NORMAL",
        route: Optional[str] = None,
        template_vars: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        \"\"\"
        Internal dispatcher resolving recipients, performing template substitution,
        sending FCM pushes, and saving notification logs.
        \"\"\"
        audience = audience.strip().upper()"""

    new_sig = """    def _dispatch_notification_to_recipients(
        db: Session,
        admin_user: Optional[User],
        audience: str,
        target_type: str,
        target_id: Optional[str],
        title: str,
        body: str,
        channel: str = "GO_ON_ADMIN",
        priority: str = "NORMAL",
        route: Optional[str] = None,
        template_vars: Optional[Dict[str, str]] = None,
        extra_data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        \"\"\"
        Internal dispatcher resolving recipients, performing template substitution,
        sending FCM pushes, and saving notification logs.
        \"\"\"
        raw_aud = audience.strip().upper()
        if raw_aud in ("STUDENT", "STUDENTS"):
            audience = "STUDENT"
        elif raw_aud in ("FACULTY", "STAFF"):
            audience = "FACULTY"
        elif raw_aud in ("HOD", "HODS"):
            audience = "HOD"
        elif raw_aud in ("ALL", "COLLEGE", "EVERYONE"):
            audience = "ALL"
        else:
            audience = raw_aud"""

    assert old_sig in content, "old_sig not found in notification_service.py"
    content = content.replace(old_sig, new_sig, 1)

    # 2. Add HOD audience handling before 'elif audience == "ALL":'
    old_all = """        elif audience == "ALL":
            if target_type == "ALL":"""

    new_all = """        elif audience == "HOD":
            if target_type == "ALL":
                recipient_users = (
                    db.query(User)
                    .filter(User.role == UserRole.HOD, User.is_active == True)
                    .all()
                )
            elif target_type == "USER":
                if not target_id:
                    raise ValueError("Target user identifier required for USER target type")
                target_clean = str(target_id).strip()
                u = db.query(User).filter(
                    User.role == UserRole.HOD,
                    User.is_active == True,
                    func.lower(User.username) == target_clean.lower()
                ).first()
                if u:
                    recipient_users = [u]
                else:
                    raise ValueError(f"HOD user '{target_id}' not found")
        elif audience == "ALL":
            if target_type == "ALL":"""

    assert old_all in content, "old_all not found in notification_service.py"
    content = content.replace(old_all, new_all, 1)

    # 3. Update data_payload with extra_data in common broadcast
    old_payload1 = """            data_payload = {
                "type": "admin_custom",
                "route": safe_route,
                "audience": audience,
                "priority": "high" if is_high else "normal",
                "channel_id": channel,
                "event_created_at_utc": now_dt.isoformat(),
            }"""

    new_payload1 = """            data_payload = {
                "type": "admin_custom",
                "route": safe_route,
                "audience": audience,
                "priority": "high" if is_high else "normal",
                "channel_id": channel,
                "event_created_at_utc": now_dt.isoformat(),
            }
            if extra_data:
                data_payload.update(extra_data)"""

    assert old_payload1 in content, "old_payload1 not found in notification_service.py"
    content = content.replace(old_payload1, new_payload1, 1)

    # 4. Update data_payload in personalized per-user messages
    old_payload2 = """            # Personalized per-user messages
            data_payload = {
                "type": "admin_custom",
                "route": safe_route,
                "audience": audience,
                "priority": "high" if is_high else "normal",
            }"""

    new_payload2 = """            # Personalized per-user messages
            data_payload = {
                "type": "admin_custom",
                "route": safe_route,
                "audience": audience,
                "priority": "high" if is_high else "normal",
            }
            if extra_data:
                data_payload.update(extra_data)"""

    assert old_payload2 in content, "old_payload2 not found in notification_service.py"
    content = content.replace(old_payload2, new_payload2, 1)

    # 5. Add dispatch_college_announcement and sync_active_college_announcements methods at end of class
    old_end = """        item.status = "CANCELLED"
        audit = AuditLog(
            user_id=admin_user.id,
            action="CANCEL_SCHEDULED_NOTIFICATION",
            details=f"Cancelled Scheduled Notification ID {sched_id} ({item.title[:40]})",
        )
        db.add(audit)
        db.commit()
        return True"""

    new_end = """        item.status = "CANCELLED"
        audit = AuditLog(
            user_id=admin_user.id,
            action="CANCEL_SCHEDULED_NOTIFICATION",
            details=f"Cancelled Scheduled Notification ID {sched_id} ({item.title[:40]})",
        )
        db.add(audit)
        db.commit()
        return True

    @staticmethod
    def dispatch_college_announcement(
        db: Session,
        announcement: Any,
        sender_user: Optional[User] = None,
    ) -> Dict[str, Any]:
        \"\"\"
        Dispatches a CollegeAnnouncement to its target audience (Students, Faculty, HOD, or All).
        Creates in-app NotificationLog entries for each eligible recipient and dispatches FCM push.
        Suppresses duplicate dispatch by checking announcement ID in data_payload.
        \"\"\"
        if not announcement or not getattr(announcement, "is_active", True):
            return {"success": False, "message": "Announcement is inactive or invalid", "recipients_count": 0}

        ann_tag = f'"announcement_id": {announcement.id}'
        existing_log_count = (
            db.query(NotificationLog.id)
            .filter(
                NotificationLog.notification_type == NotificationType.ADMIN.value,
                NotificationLog.data_payload.like(f"%{ann_tag}%"),
                NotificationLog.is_deleted == False,
            )
            .count()
        )
        if existing_log_count > 0:
            logger.info("Announcement ID %s was already dispatched (%s logs exist). Skipping duplicate.", announcement.id, existing_log_count)
            return {
                "success": True,
                "recipients_count": existing_log_count,
                "already_dispatched": True,
                "message": f"Announcement #{announcement.id} was already dispatched."
            }

        priority_val = announcement.priority.value if hasattr(announcement.priority, "value") else str(announcement.priority)
        is_high = priority_val.upper() in ("URGENT", "IMPORTANT", "HIGH")
        priority_str = "HIGH" if is_high else "NORMAL"

        extra_data = {
            "type": "announcement",
            "announcement_id": announcement.id,
            "title": announcement.title,
            "priority": priority_val,
            "target_audience": announcement.target_audience,
            "institution": getattr(announcement, "institution", "Main Campus"),
            "route": "announcements",
        }

        res = NotificationService._dispatch_notification_to_recipients(
            db=db,
            admin_user=sender_user,
            audience=announcement.target_audience,
            target_type="ALL",
            target_id=None,
            title=announcement.title,
            body=announcement.content,
            channel=NotificationChannel.GO_ON_ADMIN.value,
            priority=priority_str,
            route="announcements",
            extra_data=extra_data,
        )

        sender_id = sender_user.id if sender_user else announcement.created_by_user_id
        audit = AuditLog(
            user_id=sender_id,
            action="DISPATCH_COLLEGE_ANNOUNCEMENT",
            details=f"Announcement ID {announcement.id} '{announcement.title}' dispatched to {res.get('recipients_count', 0)} recipients (Target: {announcement.target_audience}).",
            timestamp=datetime.now(timezone.utc),
        )
        db.add(audit)
        db.commit()

        logger.info("Successfully dispatched announcement ID %s to %s recipients.", announcement.id, res.get("recipients_count", 0))
        return res

    @staticmethod
    def sync_active_college_announcements(db: Session) -> int:
        \"\"\"
        Dispatches any active CollegeAnnouncements that have not yet been dispatched to
        in-app notification logs (ensuring announcements like 'holiday' reach students).
        \"\"\"
        from app.models.principal import CollegeAnnouncement
        active_announcements = (
            db.query(CollegeAnnouncement)
            .filter(CollegeAnnouncement.is_active == True)
            .order_by(CollegeAnnouncement.id.asc())
            .all()
        )
        synced_count = 0
        for ann in active_announcements:
            ann_tag = f'"announcement_id": {ann.id}'
            has_logs = (
                db.query(NotificationLog.id)
                .filter(
                    NotificationLog.notification_type == NotificationType.ADMIN.value,
                    NotificationLog.data_payload.like(f"%{ann_tag}%"),
                    NotificationLog.is_deleted == False,
                )
                .first()
            )
            if not has_logs:
                logger.info("Syncing active college announcement ID %s: '%s'", ann.id, ann.title)
                res = NotificationService.dispatch_college_announcement(db, ann)
                if res.get("recipients_count", 0) > 0:
                    synced_count += 1
        return synced_count"""

    assert old_end in content, "old_end not found in notification_service.py"
    content = content.replace(old_end, new_end, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully patched notification_service.py")

if __name__ == "__main__":
    patch_notification_service()
