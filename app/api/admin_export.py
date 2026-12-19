"""
Super Admin Export API Endpoints.

Provides authenticated PDF and Excel (.xlsx) downloads for every page/module
of the Super Admin Portal.

Enforces server-side administrator authorization (require_admin).
Audits all administrative data downloads.
"""
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.database import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.services.admin_export_service import (
    PDF_MEDIA_TYPE,
    XLSX_MEDIA_TYPE,
    build_export_payload,
    render_admin_excel,
    render_admin_pdf,
    render_admin_csv,
)

logger = logging.getLogger("admin.export")

router = APIRouter(
    prefix="/admin/export",
    tags=["Super Admin Export Operations"],
    dependencies=[Depends(require_admin)],
)

SUPPORTED_PAGES = {
    "dashboard",
    "students",
    "faculty",
    "attendance",
    "sessions",
    "biometrics",
    "academic",
    "timetable",
    "assignments",
    "users",
    "settings",
    "notifications",
    "bulk-import",
    "password-control",
    "audit",
    "advisors",
    "class-advisors",
    "app-updates",
    "app_updates",
    "faculty-accountability",
    "accountability",
    "principal-management",
    "principal_management",
    "hod-management",
    "hod_management",
    "support-tickets",
    "support_tickets",
    "tickets",
    "support",
    "helpdesk",
    "principal-management",
    "principal_management",
    "principals",
    "principal",
    "hod-management",
    "hod_management",
    "hods",
    "hod",
}

PAGE_ALIASES = {
    # Assignments variations
    "faculty-assignments": "assignments",
    "faculty_assignments": "assignments",
    "subject-assignments": "assignments",
    "subject_assignments": "assignments",
    "faculty-subject-assignments": "assignments",
    "faculty_subject_assignments": "assignments",
    "faculty-subject-assignment": "assignments",
    "faculty_subject_assignment": "assignments",
    "faculty-subject": "assignments",
    "faculty_subject": "assignments",
    "facultyassignments": "assignments",
    "subjectassignments": "assignments",
    "facultysubjectassignments": "assignments",
    "assignment": "assignments",

    # Class advisors variations
    "class-advisors": "advisors",
    "class_advisors": "advisors",
    "class-advisor": "advisors",
    "class_advisor": "advisors",
    "advisor": "advisors",
    "advisers": "advisors",
    "adviser": "advisors",

    # Academic variations
    "classes": "academic",
    "class": "academic",
    "sections": "academic",
    "section": "academic",
    "subjects": "academic",
    "subject": "academic",
    "departments": "academic",
    "department": "academic",
    "academics": "academic",

    # Timetable variations
    "periods": "timetable",
    "period": "timetable",
    "timetables": "timetable",
    "schedule": "timetable",
    "schedules": "timetable",

    # Password control variations
    "passwords": "password-control",
    "password": "password-control",
    "password_control": "password-control",
    "passwordcontrol": "password-control",

    # Audit trail variations
    "audit-trail": "audit",
    "audit_trail": "audit",
    "audittrail": "audit",
    "audits": "audit",

        # Support tickets variations
    "support-tickets": "support-tickets",
    "support_tickets": "support-tickets",
    "supporttickets": "support-tickets",
    "tickets": "support-tickets",
    "ticket": "support-tickets",
    "support": "support-tickets",
    "helpdesk": "support-tickets",
    "help-desk": "support-tickets",

    # Principal & HOD management variations
    "principals": "principal-management",
    "principal": "principal-management",
    "principal_management": "principal-management",
    "principal-management": "principal-management",
    "principal-accounts": "principal-management",
    "principal_accounts": "principal-management",
    "principalaccounts": "principal-management",
    "hods": "hod-management",
    "hod": "hod-management",
    "hod_management": "hod-management",
    "hod-management": "hod-management",
    "hod-accounts": "hod-management",
    "hod_accounts": "hod-management",
    "hodaccounts": "hod-management",

    # App updates variations
    "app-update": "app-updates",
    "app_updates": "app-updates",
    "app_update": "app-updates",
    "appupdates": "app-updates",
    "appupdate": "app-updates",
    "updates": "app-updates",
    "update": "app-updates",

    # Entity aliases
    "student": "students",
    "faculty-members": "faculty",
    "faculties": "faculty",
    "attendances": "attendance",
    "user": "users",
    "session": "sessions",
    "biometric": "biometrics",
    "face-dataset": "biometrics",
    "face-datasets": "biometrics",
    "biometric-enrollment": "biometrics",
    "biometric_enrollment": "biometrics",
    "bulk-import": "bulk-import",
    "bulk_import": "bulk-import",
    "bulkimport": "bulk-import",
    "import": "bulk-import",
    "notification": "notifications",
    "push-notifications": "notifications",
    "push_notifications": "notifications",
}


@router.get("/{page}/{fmt}")
@router.head("/{page}/{fmt}", include_in_schema=False)
@router.get("/{page}/{fmt}/", include_in_schema=False)
@router.head("/{page}/{fmt}/", include_in_schema=False)
@router.get("/{page}")
@router.head("/{page}", include_in_schema=False)
@router.get("/{page}/", include_in_schema=False)
@router.head("/{page}/", include_in_schema=False)
def export_super_admin_page(
    page: str,
    fmt: str = "pdf",
    format: Optional[str] = Query(None, description="Format override (pdf or excel)"),
    request: Request = None,
    search: Optional[str] = Query(None, description="Search term filter"),
    class_id: Optional[int] = Query(None, description="Class Section ID filter"),
    subject_id: Optional[int] = Query(None, description="Subject ID filter"),
    faculty_id: Optional[int] = Query(None, description="Faculty ID filter"),
    status_filter: Optional[str] = Query(None, alias="status", description="Status filter"),
    department: Optional[str] = Query(None, description="Department filter"),
    institution: Optional[str] = Query(None, description="Institution filter"),
    priority: Optional[str] = Query(None, description="Priority filter"),
    date: Optional[str] = Query(None, description="Date filter (YYYY-MM-DD)"),
    day: Optional[str] = Query(None, description="Day of week filter"),
    role: Optional[str] = Query(None, description="User role filter"),
    action: Optional[str] = Query(None, description="Audit action filter"),
    limit: Optional[int] = Query(10000, description="Max records to retrieve"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    raw_page = page.strip().lower().replace("_", "-")
    norm_page = PAGE_ALIASES.get(raw_page, raw_page)
    if norm_page not in SUPPORTED_PAGES:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Export page '{page}' is not recognized. Supported pages: {sorted(list(SUPPORTED_PAGES))}",
        )

    norm_fmt = (format or fmt or "pdf").strip().lower()
    if norm_fmt in ("excel", "xlsx"):
        export_format = "excel"
        media_type = XLSX_MEDIA_TYPE
        ext = "xlsx"
    elif norm_fmt in ("csv",):
        export_format = "csv"
        media_type = "text/csv; charset=utf-8"
        ext = "csv"
    elif norm_fmt == "pdf":
        export_format = "pdf"
        media_type = PDF_MEDIA_TYPE
        ext = "pdf"
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported export format '{fmt}'. Must be 'pdf', 'excel', or 'csv'.",
        )

    # Collect active filter parameters
    params = {}
    if search:
        params["search"] = search
    if class_id is not None:
        params["class_id"] = class_id
    if subject_id is not None:
        params["subject_id"] = subject_id
    if faculty_id is not None:
        params["faculty_id"] = faculty_id
    if status_filter is not None:
        params["status"] = status_filter
    if department:
        params["department"] = department
    if institution:
        params["institution"] = institution
    if priority:
        params["priority"] = priority
    if date:
        params["date"] = date
    if day:
        params["day"] = day
    if role:
        params["role"] = role
    if action:
        params["action"] = action
    if limit:
        params["limit"] = limit

    try:
        payload = build_export_payload(
            db=db,
            page=norm_page,
            params=params,
            current_admin_username=current_user.username or "Administrator",
        )

        if export_format == "excel":
            content_bytes = render_admin_excel(payload)
        elif export_format == "csv":
            content_bytes = render_admin_csv(payload)
        else:
            content_bytes = render_admin_pdf(payload)

        # Audit the export action
        try:
            client_ip = request.client.host if request.client else "unknown"
            audit_entry = AuditLog(
                user_id=current_user.id,
                action="SUPER_ADMIN_EXPORT",
                target=norm_page.upper(),
                details=f"Format: {export_format.upper()}, Filters: {params}",
                ip_address=client_ip,
                timestamp=datetime.utcnow(),
            )
            db.add(audit_entry)
            db.commit()
        except Exception as audit_err:
            logger.warning("Failed to record export audit entry: %s", audit_err)
            db.rollback()

        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{payload.filename_prefix}_{timestamp_str}.{ext}"

        if request and request.method == "HEAD":
            return Response(
                status_code=status.HTTP_200_OK,
                media_type=media_type,
                headers={
                    "Content-Disposition": f'attachment; filename="{filename}"',
                    "Content-Length": str(len(content_bytes)),
                    "Access-Control-Expose-Headers": "Content-Disposition",
                    "Cache-Control": "no-cache, no-store, must-revalidate",
                },
            )

        return Response(
            content=content_bytes,
            media_type=media_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(len(content_bytes)),
                "Access-Control-Expose-Headers": "Content-Disposition",
                "Cache-Control": "no-cache, no-store, must-revalidate",
            },
        )
    except Exception as e:
        logger.error("Error generating export for page %s format %s: %s", page, fmt, e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate {export_format.upper()} export: {str(e)}",
        )
