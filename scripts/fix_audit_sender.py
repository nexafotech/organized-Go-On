import os

path = os.path.join("app", "services", "notification_service.py")
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

old_audit = """        sender_id = sender_user.id if sender_user else announcement.created_by_user_id
        audit = AuditLog(
            user_id=sender_id,
            action="DISPATCH_COLLEGE_ANNOUNCEMENT",
            details=f"Announcement ID {announcement.id} '{announcement.title}' dispatched to {res.get('recipients_count', 0)} recipients (Target: {announcement.target_audience}).",
            timestamp=datetime.now(timezone.utc),
        )"""

new_audit = """        sender_id = sender_user.id if sender_user else announcement.created_by_user_id
        if sender_id and not db.query(User.id).filter(User.id == sender_id).first():
            sender_id = None
        audit = AuditLog(
            user_id=sender_id,
            action="DISPATCH_COLLEGE_ANNOUNCEMENT",
            details=f"Announcement ID {announcement.id} '{announcement.title}' dispatched to {res.get('recipients_count', 0)} recipients (Target: {announcement.target_audience}).",
            timestamp=datetime.now(timezone.utc),
        )"""

assert old_audit in content, "old_audit not found"
content = content.replace(old_audit, new_audit, 1)

with open(path, "w", encoding="utf-8") as f:
    f.write(content)

print("Fixed sender_id validation in AuditLog")
