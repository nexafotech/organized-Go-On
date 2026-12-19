"""
Centralized Holiday Management API Endpoints
Provides CRUD, conflict detection, role-based visibility, and student calendar integration.
"""
import logging
from datetime import datetime, date, timezone
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from app.core.database import get_db
from app.models.holiday import Holiday, HolidayType, HolidayScope, HalfDayPeriod, HolidayStatus
from app.models.user import User, UserRole, Faculty
from app.models.student import Student
from app.api.deps import get_current_user
from app.services.holiday_service import HolidayService
from app.services.sync_bus import sync_bus

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/holidays", tags=["Holiday Management"])


# ─────────────────────────────────────────────────────────────────────────────
# Pydantic Schemas
# ─────────────────────────────────────────────────────────────────────────────

class HolidayCreateIn(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = Field(None, max_length=1000)
    holiday_type: str = Field("FULL_DAY", description="FULL_DAY or HALF_DAY")
    start_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    half_day_period: Optional[str] = Field(None, description="MORNING or AFTERNOON")
    scope: str = Field("INSTITUTION", description="INSTITUTION or DEPARTMENT")
    department: Optional[str] = None


class HolidayUpdateIn(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = None
    holiday_type: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    half_day_period: Optional[str] = None
    scope: Optional[str] = None
    department: Optional[str] = None


class HolidayCancelIn(BaseModel):
    cancellation_reason: str = Field(..., min_length=3, max_length=500)


def _get_user_department(user: User, db: Session) -> Optional[str]:
    """Helper to resolve department for HOD, Faculty, or Student."""
    role_val = user.role.value if hasattr(user.role, "value") else str(user.role)
    if role_val in (UserRole.HOD.value, UserRole.FACULTY.value, "HOD", "FACULTY"):
        f = db.query(Faculty).filter(Faculty.user_id == user.id, Faculty.is_deleted == False).first()
        if f:
            return f.department
    elif role_val in (UserRole.STUDENT.value, "STUDENT"):
        s = db.query(Student).filter(Student.user_id == user.id, Student.is_deleted == False).first()
        if s:
            return s.department
    return None


# ─────────────────────────────────────────────────────────────────────────────
# Conflict Pre-Check Endpoint (For interactive UI validation)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/check-conflict")
def check_holiday_conflict(
    start_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: str = Query(..., pattern=r"^\d{4}-\d{2}-\d{2}$"),
    scope: str = Query("INSTITUTION"),
    department: Optional[str] = Query(None),
    holiday_type: str = Query("FULL_DAY"),
    half_day_period: Optional[str] = Query(None),
    exclude_id: Optional[int] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Checks if proposed holiday dates, scope, and period conflict with any existing ACTIVE holiday.
    """
    if start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start date cannot be after end date.",
        )

    # If HOD, enforce department scope
    role_val = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    if role_val in (UserRole.HOD.value, "HOD"):
        hod_dept = _get_user_department(current_user, db)
        scope = HolidayScope.DEPARTMENT.value
        department = hod_dept

    conflict = HolidayService.check_conflict(
        db=db,
        start_date=start_date,
        end_date=end_date,
        scope=scope,
        department=department,
        holiday_type=holiday_type,
        half_day_period=half_day_period,
        exclude_holiday_id=exclude_id,
    )
    return conflict


# ─────────────────────────────────────────────────────────────────────────────
# List Holidays (Shared Calendar / List with Role-based Scoping)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("")
def list_holidays(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    scope: Optional[str] = Query(None),  # ALL, INSTITUTION, DEPARTMENT
    department: Optional[str] = Query(None),
    holiday_type: Optional[str] = Query(None),  # ALL, FULL_DAY, HALF_DAY
    status_filter: Optional[str] = Query("ALL"),  # ALL, ACTIVE, CANCELLED
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Returns holidays accessible to current authenticated user.
    - Super Admin & Principal: Sees ALL institution-wide and department-specific holidays.
    - HOD: Sees institution-wide holidays + holidays for their OWN department.
    - Faculty & Student: Sees institution-wide + their own department.
    """
    role_val = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    user_dept = _get_user_department(current_user, db)

    query = db.query(Holiday)

    # Scoping filters
    if role_val in (UserRole.ADMIN.value, UserRole.PRINCIPAL.value, "ADMIN", "PRINCIPAL"):
        if department and department.strip().upper() != "ALL":
            query = query.filter(Holiday.department == department.strip())
        if scope and scope.strip().upper() in (HolidayScope.INSTITUTION.value, HolidayScope.DEPARTMENT.value):
            query = query.filter(Holiday.scope == scope.strip().upper())
    elif role_val in (UserRole.HOD.value, "HOD"):
        # HOD sees Institution-wide + own department only
        query = query.filter(
            or_(
                Holiday.scope == HolidayScope.INSTITUTION,
                Holiday.department == user_dept,
            )
        )
        if scope and scope.strip().upper() == HolidayScope.INSTITUTION.value:
            query = query.filter(Holiday.scope == HolidayScope.INSTITUTION)
        elif scope and scope.strip().upper() == HolidayScope.DEPARTMENT.value:
            query = query.filter(Holiday.scope == HolidayScope.DEPARTMENT)
    else:
        # Faculty / Student
        query = query.filter(
            or_(
                Holiday.scope == HolidayScope.INSTITUTION,
                Holiday.department == user_dept,
            )
        )

    # Status filter
    if status_filter and status_filter.upper() in (HolidayStatus.ACTIVE.value, HolidayStatus.CANCELLED.value):
        query = query.filter(Holiday.status == status_filter.upper())

    # Holiday type filter
    if holiday_type and holiday_type.upper() in (HolidayType.FULL_DAY.value, HolidayType.HALF_DAY.value):
        query = query.filter(Holiday.holiday_type == holiday_type.upper())

    # Date range filters
    if start_date:
        query = query.filter(Holiday.end_date >= start_date)
    if end_date:
        query = query.filter(Holiday.start_date <= end_date)

    holidays = query.order_by(Holiday.start_date.desc(), Holiday.id.desc()).all()

    results = []
    for h in holidays:
        h_scope_val = h.scope.value if hasattr(h.scope, "value") else str(h.scope)
        h_type_val = h.holiday_type.value if hasattr(h.holiday_type, "value") else str(h.holiday_type)
        h_status_val = h.status.value if hasattr(h.status, "value") else str(h.status)
        h_period_val = h.half_day_period.value if hasattr(h.half_day_period, "value") and h.half_day_period else (str(h.half_day_period) if h.half_day_period else None)

        creator_name = (
            h.creator.full_name if (h.creator and getattr(h.creator, "full_name", None))
            else (h.creator.username if h.creator else "System Admin")
        )

        affects_user = (
            h_scope_val == HolidayScope.INSTITUTION.value
            or (user_dept and h.department and user_dept.strip().lower() == h.department.strip().lower())
        )

        results.append({
            "id": h.id,
            "title": h.title,
            "description": h.description,
            "holiday_type": h_type_val,
            "start_date": h.start_date,
            "end_date": h.end_date,
            "half_day_period": h_period_val,
            "scope": h_scope_val,
            "department": h.department,
            "created_by_user_id": h.created_by_user_id,
            "creator_name": creator_name,
            "creator_role": h.creator_role,
            "status": h_status_val,
            "cancellation_reason": h.cancellation_reason,
            "cancelled_at": h.cancelled_at.isoformat() if h.cancelled_at else None,
            "created_at": h.created_at.isoformat() if h.created_at else None,
            "affects_my_department": affects_user,
        })

    return results


# ─────────────────────────────────────────────────────────────────────────────
# Student / Faculty Calendar Month Integration
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/student-calendar")
def get_student_calendar_holidays(
    year: int = Query(..., ge=2020, le=2040),
    month: int = Query(..., ge=1, le=12),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Returns all active holidays applicable to the authenticated user for the given year and month.
    Used by the Day-wise Attendance Calendar widget in the Student Portal.
    """
    user_dept = _get_user_department(current_user, db)

    month_start = f"{year:04d}-{month:02d}-01"
    # Find last day of month
    if month == 12:
        month_end = f"{year:04d}-12-31"
    else:
        next_month_first = date(year, month + 1, 1)
        last_day = (next_month_first.replace(day=1) - date.resolution).day
        month_end = f"{year:04d}-{month:02d}-{last_day:02d}"

    query = db.query(Holiday).filter(
        Holiday.status == HolidayStatus.ACTIVE,
        Holiday.start_date <= month_end,
        Holiday.end_date >= month_start,
    )

    if user_dept:
        query = query.filter(
            or_(
                Holiday.scope == HolidayScope.INSTITUTION,
                Holiday.department == user_dept,
            )
        )
    else:
        query = query.filter(Holiday.scope == HolidayScope.INSTITUTION)

    holidays = query.order_by(Holiday.start_date.asc()).all()

    # Map by date string: { "2026-10-28": { ... holiday info ... } }
    calendar_map: Dict[str, Any] = {}
    for h in holidays:
        h_scope_val = h.scope.value if hasattr(h.scope, "value") else str(h.scope)
        h_type_val = h.holiday_type.value if hasattr(h.holiday_type, "value") else str(h.holiday_type)
        h_period_val = h.half_day_period.value if hasattr(h.half_day_period, "value") and h.half_day_period else (str(h.half_day_period) if h.half_day_period else None)

        s_date = datetime.strptime(max(h.start_date, month_start), "%Y-%m-%d").date()
        e_date = datetime.strptime(min(h.end_date, month_end), "%Y-%m-%d").date()

        curr = s_date
        while curr <= e_date:
            curr_str = curr.strftime("%Y-%m-%d")

            # Suggest explanatory message based on scope & type
            if h_scope_val == HolidayScope.INSTITUTION.value:
                if h_type_val == HolidayType.FULL_DAY.value:
                    explanation = "College Holiday — Attendance is not required for this date. No absence will be recorded for holiday-exempt sessions."
                else:
                    session_str = "morning" if h_period_val == HalfDayPeriod.MORNING.value else "afternoon"
                    explanation = f"Half-Day Holiday — The {session_str} sessions are exempt. Check your timetable for any remaining sessions."
            else:
                if h_type_val == HolidayType.FULL_DAY.value:
                    explanation = f"Department Holiday — This holiday applies to {h.department}. Attendance is not required for the affected sessions."
                else:
                    session_str = "morning" if h_period_val == HalfDayPeriod.MORNING.value else "afternoon"
                    explanation = f"Half-Day Holiday ({h.department}) — The {session_str} sessions are exempt. Check your timetable for any remaining sessions."

            calendar_map[curr_str] = {
                "id": h.id,
                "title": h.title,
                "description": h.description,
                "holiday_type": h_type_val,
                "start_date": h.start_date,
                "end_date": h.end_date,
                "half_day_period": h_period_val,
                "scope": h_scope_val,
                "department": h.department,
                "explanation": explanation,
            }
            curr += date.resolution

    return {
        "year": year,
        "month": month,
        "holidays": calendar_map,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Create Holiday
# ─────────────────────────────────────────────────────────────────────────────

@router.post("", status_code=status.HTTP_201_CREATED)
def create_holiday(
    payload: HolidayCreateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Creates a new holiday with role permissions enforcement, conflict validation,
    and automatic notification dispatch.
    """
    title = payload.title.strip()
    scope = payload.scope.strip().upper()
    if scope not in (HolidayScope.INSTITUTION.value, HolidayScope.DEPARTMENT.value):
        scope = HolidayScope.INSTITUTION.value

    holiday_type = payload.holiday_type.strip().upper()
    if holiday_type not in (HolidayType.FULL_DAY.value, HolidayType.HALF_DAY.value):
        holiday_type = HolidayType.FULL_DAY.value

    half_day_period = None
    if holiday_type == HolidayType.HALF_DAY.value:
        half_day_period = (payload.half_day_period or "MORNING").strip().upper()
        if half_day_period not in (HalfDayPeriod.MORNING.value, HalfDayPeriod.AFTERNOON.value):
            half_day_period = HalfDayPeriod.MORNING.value

    start_date = payload.start_date.strip()
    end_date = payload.end_date.strip()
    if start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start date cannot be after end date.",
        )

    # Resolve department
    user_dept = _get_user_department(current_user, db)
    target_dept = payload.department.strip() if payload.department else None

    # Role permission check
    allowed, err_msg = HolidayService.validate_role_permissions(
        current_user=current_user,
        user_dept=user_dept,
        scope=scope,
        target_dept=target_dept,
        action="create",
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=err_msg,
        )

    # For HOD, auto-assign their authorized department
    role_val = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    if role_val in (UserRole.HOD.value, "HOD"):
        scope = HolidayScope.DEPARTMENT.value
        target_dept = user_dept

    if scope == HolidayScope.DEPARTMENT.value and not target_dept:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Department name is required for department-specific holidays.",
        )

    # Conflict check
    conflict = HolidayService.check_conflict(
        db=db,
        start_date=start_date,
        end_date=end_date,
        scope=scope,
        department=target_dept,
        holiday_type=holiday_type,
        half_day_period=half_day_period,
    )
    if conflict["has_conflict"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=conflict["message"],
        )

    # Create record
    holiday = Holiday(
        title=title,
        description=payload.description.strip() if payload.description else None,
        holiday_type=holiday_type,
        start_date=start_date,
        end_date=end_date,
        half_day_period=half_day_period,
        scope=scope,
        department=target_dept if scope == HolidayScope.DEPARTMENT.value else None,
        created_by_user_id=current_user.id,
        creator_role=role_val,
        status=HolidayStatus.ACTIVE,
    )
    db.add(holiday)
    db.commit()
    db.refresh(holiday)

    logger.info("[Holiday] Holiday #%s '%s' created by %s (%s)", holiday.id, holiday.title, current_user.username, role_val)

    # Dispatch notifications
    dispatch_res = HolidayService.dispatch_holiday_notifications(
        db=db,
        holiday=holiday,
        action="DECLARED",
    )
    sync_bus.publish(entity="holidays", action="CREATE", entity_id=holiday.id, department=holiday.department)
    sync_bus.publish(entity="notifications", action="HOLIDAY_DECLARED", entity_id=holiday.id, department=holiday.department)

    return {
        "success": True,
        "message": f"Holiday '{holiday.title}' successfully created.",
        "id": holiday.id,
        "title": holiday.title,
        "start_date": holiday.start_date,
        "end_date": holiday.end_date,
        "scope": scope,
        "department": holiday.department,
        "recipients_count": dispatch_res.get("recipients_count", 0),
        "devices_sent": dispatch_res.get("devices_sent", 0),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Update Holiday
# ─────────────────────────────────────────────────────────────────────────────

@router.put("/{holiday_id}")
def update_holiday(
    holiday_id: int,
    payload: HolidayUpdateIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Updates an active holiday with role permission enforcement and conflict validation.
    """
    holiday = db.query(Holiday).filter(Holiday.id == holiday_id).first()
    if not holiday:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Holiday #{holiday_id} not found.",
        )

    if holiday.status == HolidayStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cancelled holidays cannot be edited. Declare a new holiday instead.",
        )

    role_val = current_user.role.value if hasattr(current_user.role, "value") else str(current_user.role)
    user_dept = _get_user_department(current_user, db)

    new_title = payload.title.strip() if payload.title is not None else holiday.title
    new_desc = payload.description.strip() if payload.description is not None else holiday.description
    new_scope = (
        payload.scope.strip().upper()
        if payload.scope
        else (holiday.scope.value if hasattr(holiday.scope, "value") else str(holiday.scope))
    )
    if new_scope not in (HolidayScope.INSTITUTION.value, HolidayScope.DEPARTMENT.value):
        new_scope = HolidayScope.INSTITUTION.value

    new_type = (
        payload.holiday_type.strip().upper()
        if payload.holiday_type
        else (holiday.holiday_type.value if hasattr(holiday.holiday_type, "value") else str(holiday.holiday_type))
    )
    if new_type not in (HolidayType.FULL_DAY.value, HolidayType.HALF_DAY.value):
        new_type = HolidayType.FULL_DAY.value

    new_period = None
    if new_type == HolidayType.HALF_DAY.value:
        existing_period = (
            holiday.half_day_period.value
            if hasattr(holiday.half_day_period, "value") and holiday.half_day_period
            else holiday.half_day_period
        )
        new_period = (payload.half_day_period or existing_period or HalfDayPeriod.MORNING.value).strip().upper()
        if new_period not in (HalfDayPeriod.MORNING.value, HalfDayPeriod.AFTERNOON.value):
            new_period = HalfDayPeriod.MORNING.value

    new_start = payload.start_date.strip() if payload.start_date else holiday.start_date
    new_end = payload.end_date.strip() if payload.end_date else holiday.end_date
    if new_start > new_end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Start date cannot be after end date.",
        )

    target_dept = payload.department.strip() if payload.department else holiday.department
    if new_scope == HolidayScope.INSTITUTION.value:
        target_dept = None

    allowed, err_msg = HolidayService.validate_role_permissions(
        current_user=current_user,
        user_dept=user_dept,
        scope=new_scope,
        target_dept=target_dept,
        action="update",
        target_holiday=holiday,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=err_msg,
        )

    if role_val in (UserRole.HOD.value, "HOD"):
        new_scope = HolidayScope.DEPARTMENT.value
        target_dept = user_dept

    if new_scope == HolidayScope.DEPARTMENT.value and not target_dept:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Department name is required for department-specific holidays.",
        )

    conflict = HolidayService.check_conflict(
        db=db,
        start_date=new_start,
        end_date=new_end,
        scope=new_scope,
        department=target_dept,
        holiday_type=new_type,
        half_day_period=new_period,
        exclude_holiday_id=holiday_id,
    )
    if conflict["has_conflict"]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=conflict["message"],
        )

    holiday.title = new_title
    holiday.description = new_desc or None
    holiday.holiday_type = new_type
    holiday.start_date = new_start
    holiday.end_date = new_end
    holiday.half_day_period = new_period
    holiday.scope = new_scope
    holiday.department = target_dept
    holiday.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(holiday)

    logger.info("[Holiday] Holiday #%s updated by %s (%s)", holiday.id, current_user.username, role_val)

    dispatch_res = HolidayService.dispatch_holiday_notifications(
        db=db,
        holiday=holiday,
        action="UPDATED",
    )
    sync_bus.publish(entity="holidays", action="UPDATE", entity_id=holiday.id, department=holiday.department)
    sync_bus.publish(entity="notifications", action="HOLIDAY_UPDATED", entity_id=holiday.id, department=holiday.department)

    return {
        "success": True,
        "message": f"Holiday '{holiday.title}' successfully updated.",
        "id": holiday.id,
        "title": holiday.title,
        "start_date": holiday.start_date,
        "end_date": holiday.end_date,
        "scope": new_scope,
        "department": holiday.department,
        "recipients_count": dispatch_res.get("recipients_count", 0),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Cancel Holiday
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/{holiday_id}/cancel")
def cancel_holiday(
    holiday_id: int,
    payload: HolidayCancelIn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Cancels an active holiday with audit trail and sends cancellation update notifications.
    """
    holiday = db.query(Holiday).filter(Holiday.id == holiday_id).first()
    if not holiday:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Holiday #{holiday_id} not found.",
        )

    if holiday.status == HolidayStatus.CANCELLED:
        return {
            "success": True,
            "already_cancelled": True,
            "message": "Holiday is already cancelled.",
            "id": holiday.id,
        }

    user_dept = _get_user_department(current_user, db)
    allowed, err_msg = HolidayService.validate_role_permissions(
        current_user=current_user,
        user_dept=user_dept,
        scope=holiday.scope.value if hasattr(holiday.scope, "value") else str(holiday.scope),
        target_dept=holiday.department,
        action="cancel",
        target_holiday=holiday,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=err_msg,
        )

    reason = payload.cancellation_reason.strip()
    now_utc = datetime.now(timezone.utc)

    holiday.status = HolidayStatus.CANCELLED
    holiday.cancellation_reason = reason
    holiday.cancelled_by_user_id = current_user.id
    holiday.cancelled_at = now_utc
    holiday.updated_at = now_utc

    db.commit()
    db.refresh(holiday)

    logger.info("[Holiday] Holiday #%s cancelled by %s (Reason: %s)", holiday.id, current_user.username, reason)

    # Dispatch cancellation notifications
    dispatch_res = HolidayService.dispatch_holiday_notifications(
        db=db,
        holiday=holiday,
        action="CANCELLED",
        cancellation_reason=reason,
    )
    sync_bus.publish(entity="holidays", action="CANCEL", entity_id=holiday.id, department=holiday.department)
    sync_bus.publish(entity="notifications", action="HOLIDAY_CANCELLED", entity_id=holiday.id, department=holiday.department)

    return {
        "success": True,
        "message": f"Holiday '{holiday.title}' has been cancelled.",
        "id": holiday.id,
        "status": "CANCELLED",
        "recipients_count": dispatch_res.get("recipients_count", 0),
    }
