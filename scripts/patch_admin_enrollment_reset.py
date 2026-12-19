with open("app/api/admin_enrollment.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Imports
target_imp = "from app.services.recognition_index import recognition_index"
replacement_imp = """from app.services.recognition_index import recognition_index
from app.models.notification import NotificationLog, NotificationChannel, NotificationDeliveryStatus
from datetime import datetime, timezone"""

if target_imp not in content:
    target_imp = target_imp.replace("\n", "\r\n")
    replacement_imp = replacement_imp.replace("\n", "\r\n")

assert target_imp in content, "target_imp not found"
content = content.replace(target_imp, replacement_imp, 1)

# 2. Reset method
target_reset = """    audit = AuditLog(
        user_id=current_user.id,
        action="BIOMETRIC_RESET",
        target=student.roll_number,
        details=f"Admin revoked and deleted {deleted_count} biometric template(s) and {deleted_files_count} dataset photo(s) for student #{student.id} ({student.full_name}, Roll: {student.roll_number})"
    )
    db.add(audit)
    db.commit()"""

replacement_reset = """    audit = AuditLog(
        user_id=current_user.id,
        action="BIOMETRIC_RESET",
        target=student.roll_number,
        details=f"Admin revoked and deleted {deleted_count} biometric template(s) and {deleted_files_count} dataset photo(s) for student #{student.id} ({student.full_name}, Roll: {student.roll_number})"
    )
    db.add(audit)

    # Truthfully notify the student in-app so their mobile/web profile invalidates and prompts re-enrollment
    if student.user_id:
        notif = NotificationLog(
            user_id=student.user_id,
            notification_type="ACCOUNT",
            channel_id=NotificationChannel.GO_ON_ACCOUNT.value,
            title="Biometric Face Profile Reset",
            body="Your facial recognition biometric templates were revoked/reset by College Administration. Please re-enroll your face biometrics for classroom attendance.",
            data_payload=json.dumps({"action": "BIOMETRIC_RESET", "route": "/biometric-enrollment"}),
            status=NotificationDeliveryStatus.STORED.value,
            created_at=datetime.now(timezone.utc),
        )
        db.add(notif)

    db.commit()"""

if target_reset not in content:
    target_reset = target_reset.replace("\n", "\r\n")
    replacement_reset = replacement_reset.replace("\n", "\r\n")

assert target_reset in content, "target_reset not found"
content = content.replace(target_reset, replacement_reset, 1)

with open("app/api/admin_enrollment.py", "w", encoding="utf-8") as f:
    f.write(content)

print("Successfully patched app/api/admin_enrollment.py")
