import os

path = os.path.join("app", "api", "faculty_recognition.py")
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

import_target = "from app.engines.attendance_engine import record_manual_attendance, get_ist_now"
import_replacement = """from app.engines.attendance_engine import record_manual_attendance, get_ist_now
from app.services.notification_service import NotificationService"""

if import_target in text and "from app.services.notification_service import NotificationService" not in text:
    text = text.replace(import_target, import_replacement, 1)

target_dispatch = """    # Log to AuditLog
    audit = AuditLog(
        user_id=current_user.id,
        action="CONFIRM_FACIAL_RECOGNITION",
        details=f"Faculty confirmed {len(marked_records)} biometric attendance records for Session #{session_id}"
    )
    db.add(audit)
    db.commit()

    return {"""

replace_dispatch = """    # Log to AuditLog
    audit = AuditLog(
        user_id=current_user.id,
        action="CONFIRM_FACIAL_RECOGNITION",
        details=f"Faculty confirmed {len(marked_records)} biometric attendance records for Session #{session_id}"
    )
    db.add(audit)
    db.commit()

    try:
        NotificationService.send_attendance_marking_notifications(
            db=db,
            session_id=session_id,
            records_data=[{
                "student_id": r["student_id"],
                "status": r["status"],
                "od_reason": None,
            } for r in marked_records],
        )
    except Exception as exc:
        logger.error(f"Failed to dispatch facial recognition attendance notifications for session {session_id}: {exc}", exc_info=True)

    return {"""

if target_dispatch in text:
    text = text.replace(target_dispatch, replace_dispatch, 1)

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
print("Updated app/api/faculty_recognition.py successfully")
