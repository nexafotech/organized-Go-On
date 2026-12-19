from fastapi import APIRouter
from app.api.auth import router as auth_router
from app.api.admin import router as admin_router
from app.api.faculty import router as faculty_router
from app.api.faculty_sessions import router as faculty_sessions_router
from app.api.admin_sessions import router as admin_sessions_router
from app.api.admin_enrollment import router as admin_enrollment_router
from app.api.faculty_recognition import router as faculty_recognition_router, batch_router as faculty_batch_recognition_router
from app.api.faculty_reports_export import router as faculty_reports_export_router
from app.api.student import router as student_router
from app.api.admin_settings import router as admin_settings_router
from app.api.admin_settings import audit_router as audit_router
from app.api.notifications import router as notifications_router, admin_router as admin_notifications_router
from app.api.admin_export import router as admin_export_router
from app.api.admin_app_updates import router as admin_app_updates_router
from app.api.app_updates import router as app_updates_router
from app.api.hod import router as hod_router
from app.api.admin_hod_integration import router as admin_hod_integration_router
from app.api.principal import router as principal_router
from app.api.admin_faculty_accountability import router as admin_faculty_accountability_router
from app.api.sync import router as sync_router
from app.api.holidays import router as holidays_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(admin_router)
api_router.include_router(admin_export_router)
api_router.include_router(faculty_router)
api_router.include_router(faculty_sessions_router)
api_router.include_router(admin_sessions_router)
api_router.include_router(admin_enrollment_router)
api_router.include_router(faculty_recognition_router)
api_router.include_router(faculty_batch_recognition_router)
api_router.include_router(faculty_reports_export_router)
# M4
api_router.include_router(student_router)
api_router.include_router(admin_settings_router)
api_router.include_router(audit_router)
# Phase 11: Push Notifications & Reminders
api_router.include_router(notifications_router)
api_router.include_router(admin_notifications_router)
# Phase 12: Android APK Update Management & In-App Distribution
api_router.include_router(admin_app_updates_router)
api_router.include_router(app_updates_router)
# Phase 13: HOD Management, Faculty Substitutions, and Support Helpdesk
api_router.include_router(hod_router)
api_router.include_router(admin_hod_integration_router)
# Phase 14: Principal Management, College Oversight, Approvals & Support Tickets
api_router.include_router(principal_router)
# Phase 15: Super Admin Class-Wise Attendance Tracking & Faculty Accountability
api_router.include_router(admin_faculty_accountability_router)
# Phase 16: Centralized Real-Time Data Synchronization & SSE
api_router.include_router(sync_router)
# Centralized Holiday Management
api_router.include_router(holidays_router)

@api_router.get("/health")
def api_health_check():
    return {"status": "ok", "api": "v1"}

@api_router.get("/health/ready")
def api_readiness_check():
    from app.core.database import SessionLocal
    from sqlalchemy import text
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        from app.engines.recognition.factory import RecognitionEngineFactory
        return {
            "status": "ready",
            "database": "connected",
            "face_engine": RecognitionEngineFactory.get_engine_diagnostics(initialize_if_local=True),
        }
    finally:
        db.close()
