import os

def patch_principal():
    path = os.path.join("app", "api", "principal.py")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add NotificationService import
    old_imp = "from app.models.notification import NotificationLog"
    new_imp = "from app.models.notification import NotificationLog\nfrom app.services.notification_service import NotificationService"
    assert old_imp in content, "old_imp not found in principal.py"
    content = content.replace(old_imp, new_imp, 1)

    # 2. Update get_principal_communications
    old_comm_get = """    return [{
        "id": a.id,
        "title": a.title,
        "content": a.content,
        "priority": a.priority.value if hasattr(a.priority, "value") else str(a.priority),
        "target_audience": a.target_audience,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    } for a in announcements]"""

    new_comm_get = """    return [{
        "id": a.id,
        "title": a.title,
        "content": a.content,
        "priority": a.priority.value if hasattr(a.priority, "value") else str(a.priority),
        "target_audience": a.target_audience,
        "institution": a.institution,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    } for a in announcements]"""

    assert old_comm_get in content, "old_comm_get not found in principal.py"
    content = content.replace(old_comm_get, new_comm_get, 1)

    # 3. Update create_principal_announcement
    old_comm_post = """    db.commit()
    db.refresh(announcement)

    return {
        "message": "Announcement published successfully.",
        "id": announcement.id,
        "title": announcement.title,
    }"""

    new_comm_post = """    db.commit()
    db.refresh(announcement)

    # Immediately dispatch in-app notifications and FCM push to eligible audience
    dispatch_res = NotificationService.dispatch_college_announcement(
        db=db,
        announcement=announcement,
        sender_user=current_user,
    )

    return {
        "message": "Announcement published successfully.",
        "id": announcement.id,
        "title": announcement.title,
        "target_audience": announcement.target_audience,
        "priority": announcement.priority.value if hasattr(announcement.priority, "value") else str(announcement.priority),
        "dispatched_count": dispatch_res.get("recipients_count", 0),
        "devices_targeted": dispatch_res.get("devices_targeted", 0),
        "devices_sent": dispatch_res.get("devices_sent", 0),
    }"""

    assert old_comm_post in content, "old_comm_post not found in principal.py"
    content = content.replace(old_comm_post, new_comm_post, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully patched principal.py")

def patch_student():
    path = os.path.join("app", "api", "student.py")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Import CollegeAnnouncement if not present
    if "from app.models.principal import CollegeAnnouncement" not in content:
        content = "from app.models.principal import CollegeAnnouncement\n" + content

    # Add student announcements endpoint at end of file
    endpoint_code = """

@router.get("/announcements")
def get_student_announcements(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
):
    \"\"\"
    Returns active announcements visible to students (target_audience ALL or STUDENTS).
    \"\"\"
    announcements = (
        db.query(CollegeAnnouncement)
        .filter(
            CollegeAnnouncement.is_active == True,
            CollegeAnnouncement.target_audience.in_(["ALL", "STUDENTS", "STUDENT"]),
        )
        .order_by(CollegeAnnouncement.created_at.desc())
        .limit(20)
        .all()
    )
    return [{
        "id": a.id,
        "title": a.title,
        "content": a.content,
        "priority": a.priority.value if hasattr(a.priority, "value") else str(a.priority),
        "target_audience": a.target_audience,
        "institution": a.institution,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    } for a in announcements]
"""
    if "@router.get(\"/announcements\")" not in content:
        content += endpoint_code

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully patched student.py")

def patch_main():
    path = os.path.join("app", "main.py")
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    old_loop = """            try:
                NotificationService.process_due_scheduled_notifications(db)
                NotificationService.check_and_send_next_class_reminders(db)
            finally:"""

    new_loop = """            try:
                NotificationService.process_due_scheduled_notifications(db)
                NotificationService.check_and_send_next_class_reminders(db)
                NotificationService.sync_active_college_announcements(db)
            finally:"""

    if old_loop in content:
        content = content.replace(old_loop, new_loop, 1)

    old_life = """@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Launch background scheduler task
    task = asyncio.create_task(next_class_reminder_scheduler_loop())
    yield"""

    new_life = """@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Launch background scheduler task
    task = asyncio.create_task(next_class_reminder_scheduler_loop())
    try:
        from app.core.database import SessionLocal
        from app.services.notification_service import NotificationService
        startup_db = SessionLocal()
        try:
            NotificationService.sync_active_college_announcements(startup_db)
        finally:
            startup_db.close()
    except Exception as exc:
        scheduler_logger.warning("Startup announcement sync error: %s", exc)
    yield"""

    if old_life in content:
        content = content.replace(old_life, new_life, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Successfully patched main.py")

if __name__ == "__main__":
    patch_principal()
    patch_student()
    patch_main()
