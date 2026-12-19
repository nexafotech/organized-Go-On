"""
M4: Admin Settings API

Covers:
  - GET/PUT /admin/settings/auth        — Authentication configuration
  - GET/PUT /admin/settings/attendance-policy — Attendance policy engine config
  - GET/PUT /admin/settings/ai           — AI/recognition settings
  - GET     /admin/audit                — Paginated audit log viewer
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.core.database import get_db
from app.models.policy import AttendancePolicy, SystemSetting
from app.models.audit import AuditLog
from app.models.user import User
from app.schemas.policy import (
    AttendancePolicyOut, AttendancePolicyUpdate,
    AuthSettingsOut, AuthSettingsUpdate,
    AISettingsOut, AISettingsUpdate,
    SystemSettingOut, SystemSettingUpdate,
    AuditLogOut,
    PolicyAuditHistoryItem,
    AttendanceFormulaPreviewRequest, AttendanceFormulaPreviewResponse,
)
from app.api.deps import require_admin
from app.engines.policy_engine import get_active_policy
from app.core.datetime_utils import normalize_utc_datetime

router = APIRouter(
    prefix="/admin/settings",
    tags=["Admin Settings"],
    dependencies=[Depends(require_admin)]
)

audit_router = APIRouter(
    prefix="/admin/audit",
    tags=["Admin Audit"],
    dependencies=[Depends(require_admin)]
)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

DEFAULT_AUTH_SETTINGS = {
    "auth.faculty_login_method": ("USERNAME", "Login identifier for faculty: USERNAME | FACULTY_ID | EMAIL"),
    "auth.student_login_method": ("REGISTER_NUMBER", "Login identifier for students: REGISTER_NUMBER | USERNAME | EMAIL"),
    "auth.min_password_length": ("8", "Minimum password length"),
    "auth.require_uppercase": ("true", "Require at least one uppercase letter"),
    "auth.require_digit": ("true", "Require at least one digit"),
    "auth.require_special": ("false", "Require at least one special character"),
    "auth.max_failed_attempts": ("5", "Max failed login attempts before lockout (0 = disabled)"),
    "auth.lock_duration_minutes": ("30", "Account lock duration in minutes"),
    "auth.session_days": ("7", "Session/token lifetime in days"),
    "auth.force_change_on_reset": ("true", "Force password change after admin reset"),
    "auth.password_expiry_days": ("0", "Password expiry in days (0 = never expires)"),
}

DEFAULT_AI_SETTINGS = {
    "ai.quantized_model": ("true", "Use quantized/mobile model (ON=quantized, OFF=full-precision)"),
    "ai.recognition_threshold": ("0.45", "Distance threshold for confident face match"),
    "ai.uncertain_threshold": ("0.60", "Distance threshold for uncertain face match"),
    "ai.min_face_size_px": ("50", "Minimum face bounding box size in pixels"),
    "ai.image_quality_threshold": ("0.5", "Minimum image quality score (0.0-1.0)"),
    "ai.performance_mode": ("BALANCED", "AI performance mode: BALANCED | ACCURACY | SPEED"),
}


def _get_or_create_setting(db: Session, key: str, default_value: str, description: str = "") -> SystemSetting:
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        setting = SystemSetting(key=key, value=default_value, description=description)
        db.add(setting)
        db.commit()
        db.refresh(setting)
    return setting


def _get_val(db: Session, key: str, default: str) -> str:
    s = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    return s.value if s else default


def _set_val(db: Session, key: str, value: str, description: str = ""):
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if setting:
        setting.value = value
        setting.updated_at = datetime.now(timezone.utc)
    else:
        setting = SystemSetting(key=key, value=value, description=description)
        db.add(setting)
    db.commit()


def _ensure_defaults(db: Session, defaults: dict):
    """Ensure all default settings exist in the database."""
    for key, (default_val, description) in defaults.items():
        _get_or_create_setting(db, key, default_val, description)


# ─────────────────────────────────────────────────────────────────────────────
# Auth Settings
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/auth", response_model=AuthSettingsOut)
def get_auth_settings(db: Session = Depends(get_db)):
    """Get all authentication configuration settings."""
    _ensure_defaults(db, DEFAULT_AUTH_SETTINGS)
    return AuthSettingsOut(
        faculty_login_method=_get_val(db, "auth.faculty_login_method", "USERNAME"),
        student_login_method=_get_val(db, "auth.student_login_method", "REGISTER_NUMBER"),
        min_password_length=int(_get_val(db, "auth.min_password_length", "8")),
        require_uppercase=_get_val(db, "auth.require_uppercase", "true") == "true",
        require_digit=_get_val(db, "auth.require_digit", "true") == "true",
        require_special=_get_val(db, "auth.require_special", "false") == "true",
        max_failed_attempts=int(_get_val(db, "auth.max_failed_attempts", "5")),
        lock_duration_minutes=int(_get_val(db, "auth.lock_duration_minutes", "30")),
        session_days=int(_get_val(db, "auth.session_days", "7")),
        force_change_on_reset=_get_val(db, "auth.force_change_on_reset", "true") == "true",
        password_expiry_days=int(_get_val(db, "auth.password_expiry_days", "0")),
    )


@router.put("/auth", response_model=AuthSettingsOut)
def update_auth_settings(
    data: AuthSettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Update authentication configuration settings."""
    updates = {}
    if data.faculty_login_method is not None:
        valid = ["USERNAME", "FACULTY_ID", "EMAIL"]
        if data.faculty_login_method not in valid:
            raise HTTPException(400, detail=f"faculty_login_method must be one of {valid}")
        updates["auth.faculty_login_method"] = data.faculty_login_method
    if data.student_login_method is not None:
        valid = ["REGISTER_NUMBER", "USERNAME", "EMAIL"]
        if data.student_login_method not in valid:
            raise HTTPException(400, detail=f"student_login_method must be one of {valid}")
        updates["auth.student_login_method"] = data.student_login_method
    if data.min_password_length is not None:
        updates["auth.min_password_length"] = str(data.min_password_length)
    if data.require_uppercase is not None:
        updates["auth.require_uppercase"] = "true" if data.require_uppercase else "false"
    if data.require_digit is not None:
        updates["auth.require_digit"] = "true" if data.require_digit else "false"
    if data.require_special is not None:
        updates["auth.require_special"] = "true" if data.require_special else "false"
    if data.max_failed_attempts is not None:
        updates["auth.max_failed_attempts"] = str(data.max_failed_attempts)
    if data.lock_duration_minutes is not None:
        updates["auth.lock_duration_minutes"] = str(data.lock_duration_minutes)
    if data.session_days is not None:
        updates["auth.session_days"] = str(data.session_days)
    if data.force_change_on_reset is not None:
        updates["auth.force_change_on_reset"] = "true" if data.force_change_on_reset else "false"
    if data.password_expiry_days is not None:
        updates["auth.password_expiry_days"] = str(data.password_expiry_days)

    for key, value in updates.items():
        _set_val(db, key, value)

    # Audit log
    log = AuditLog(
        user_id=current_user.id,
        action="UPDATE_AUTH_SETTINGS",
        details=f"Updated: {list(updates.keys())}",
    )
    db.add(log)
    db.commit()

    return get_auth_settings(db)


# ─────────────────────────────────────────────────────────────────────────────
# Attendance Policy
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/attendance-policy", response_model=AttendancePolicyOut)
def get_attendance_policy(db: Session = Depends(get_db)):
    """Get the active attendance policy configuration."""
    policy = get_active_policy(db)
    return policy


@router.put("/attendance-policy", response_model=AttendancePolicyOut)
def update_attendance_policy(
    data: AttendancePolicyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """Update the active attendance policy configuration with full validation and change auditing."""
    policy = get_active_policy(db)

    valid_units = ["PERIOD", "HOUR"]
    valid_unmarked = ["PRESENT", "ABSENT", "NOT_ENTERED", "EXCLUDED"]
    valid_od_modes = ["COUNT_AS_PRESENT", "EXCLUDE_FROM_DENOMINATOR", "COUNT_SEPARATELY"]
    valid_leave = ["ABSENT", "EXCLUDED"]
    valid_calc_modes = ["RECORD_BASED", "IMPACT_BASED"]

    # Threshold Validation & Automatic Harmonization
    if data.minimum_percentage is not None:
        if not (0.0 <= data.minimum_percentage <= 100.0):
            raise HTTPException(400, detail="minimum_percentage must be between 0.0% and 100.0%")
        # Harmonize warning and critical thresholds if not explicitly overridden
        if data.warning_threshold is None:
            data.warning_threshold = data.minimum_percentage
        if data.critical_threshold is None:
            data.critical_threshold = max(0.0, data.minimum_percentage - 10.0)

    target_min = data.minimum_percentage if data.minimum_percentage is not None else policy.minimum_percentage
    target_warn = data.warning_threshold if data.warning_threshold is not None else policy.warning_threshold
    target_crit = data.critical_threshold if data.critical_threshold is not None else policy.critical_threshold

    if target_crit is not None and target_warn is not None:
        if not (0.0 <= target_crit <= 100.0) or not (0.0 <= target_warn <= 100.0):
            raise HTTPException(400, detail="Attendance thresholds must be between 0.0% and 100.0%")
        if target_crit > target_warn:
            raise HTTPException(400, detail="Critical shortage threshold cannot exceed Warning threshold (critical <= warning)")

    # Track modifications for audit log
    changes = []

    def _track_change(field: str, old_v, new_v):
        if old_v != new_v:
            changes.append(f"{field}: {old_v} -> {new_v}")

    if data.calculation_unit is not None:
        if data.calculation_unit not in valid_units:
            raise HTTPException(400, detail=f"calculation_unit must be one of {valid_units}")
        _track_change("calculation_unit", policy.calculation_unit, data.calculation_unit)
        policy.calculation_unit = data.calculation_unit

    if data.minimum_percentage is not None:
        _track_change("minimum_percentage", policy.minimum_percentage, data.minimum_percentage)
        policy.minimum_percentage = data.minimum_percentage
    if data.warning_threshold is not None:
        _track_change("warning_threshold", policy.warning_threshold, data.warning_threshold)
        policy.warning_threshold = data.warning_threshold
    if data.critical_threshold is not None:
        _track_change("critical_threshold", policy.critical_threshold, data.critical_threshold)
        policy.critical_threshold = data.critical_threshold

    if data.unmarked_behavior is not None:
        if data.unmarked_behavior not in valid_unmarked:
            raise HTTPException(400, detail=f"unmarked_behavior must be one of {valid_unmarked}")
        _track_change("unmarked_behavior", policy.unmarked_behavior, data.unmarked_behavior)
        policy.unmarked_behavior = data.unmarked_behavior

    if data.exclude_no_class is not None:
        _track_change("exclude_no_class", policy.exclude_no_class, data.exclude_no_class)
        policy.exclude_no_class = data.exclude_no_class
    if data.exclude_suspended is not None:
        _track_change("exclude_suspended", policy.exclude_suspended, data.exclude_suspended)
        policy.exclude_suspended = data.exclude_suspended
    if data.exclude_timetable_not_set is not None:
        _track_change("exclude_timetable_not_set", policy.exclude_timetable_not_set, data.exclude_timetable_not_set)
        policy.exclude_timetable_not_set = data.exclude_timetable_not_set

    if data.od_enabled is not None:
        _track_change("od_enabled", policy.od_enabled, data.od_enabled)
        policy.od_enabled = data.od_enabled
    if data.od_faculty_can_mark is not None:
        _track_change("od_faculty_can_mark", policy.od_faculty_can_mark, data.od_faculty_can_mark)
        policy.od_faculty_can_mark = data.od_faculty_can_mark
    if data.od_require_reason is not None:
        _track_change("od_require_reason", policy.od_require_reason, data.od_require_reason)
        policy.od_require_reason = data.od_require_reason
    if data.od_require_approval is not None:
        _track_change("od_require_approval", policy.od_require_approval, data.od_require_approval)
        policy.od_require_approval = data.od_require_approval
    if data.od_allow_retroactive is not None:
        _track_change("od_allow_retroactive", policy.od_allow_retroactive, data.od_allow_retroactive)
        policy.od_allow_retroactive = data.od_allow_retroactive
    if data.od_allow_multiple_periods is not None:
        _track_change("od_allow_multiple_periods", policy.od_allow_multiple_periods, data.od_allow_multiple_periods)
        policy.od_allow_multiple_periods = data.od_allow_multiple_periods

    if data.od_calculation_mode is not None:
        if data.od_calculation_mode not in valid_od_modes:
            raise HTTPException(400, detail=f"od_calculation_mode must be one of {valid_od_modes}")
        _track_change("od_calculation_mode", policy.od_calculation_mode, data.od_calculation_mode)
        policy.od_calculation_mode = data.od_calculation_mode

    if data.leave_calculation_mode is not None:
        if data.leave_calculation_mode not in valid_leave:
            raise HTTPException(400, detail=f"leave_calculation_mode must be one of {valid_leave}")
        _track_change("leave_calculation_mode", policy.leave_calculation_mode, data.leave_calculation_mode)
        policy.leave_calculation_mode = data.leave_calculation_mode

    if "calculation_mode" in data.model_fields_set:
        if data.calculation_mode is None or data.calculation_mode not in valid_calc_modes:
            raise HTTPException(400, detail=f"calculation_mode must be one of {valid_calc_modes}")
        _track_change("calculation_mode", policy.calculation_mode, data.calculation_mode)
        policy.calculation_mode = data.calculation_mode

    # Validation helper for impact fields
    import math
    def _val_impact(name: str, val: Optional[float]):
        if val is not None:
            if math.isnan(val) or math.isinf(val):
                raise HTTPException(400, detail=f"{name} must be a valid finite number")
            if val < 0.0:
                raise HTTPException(400, detail=f"{name} cannot be negative")
            if val > 100.0:
                raise HTTPException(400, detail=f"{name} exceeds maximum allowable magnitude (100%)")
            return val
        return None

    if data.period_present_gain is not None:
        v = _val_impact("period_present_gain", data.period_present_gain)
        _track_change("period_present_gain", policy.period_present_gain, v)
        policy.period_present_gain = v
    if data.period_absent_loss is not None:
        v = _val_impact("period_absent_loss", data.period_absent_loss)
        _track_change("period_absent_loss", policy.period_absent_loss, v)
        policy.period_absent_loss = v
    if data.class_present_gain is not None:
        v = _val_impact("class_present_gain", data.class_present_gain)
        _track_change("class_present_gain", policy.class_present_gain, v)
        policy.class_present_gain = v
    if data.class_absent_loss is not None:
        v = _val_impact("class_absent_loss", data.class_absent_loss)
        _track_change("class_absent_loss", policy.class_absent_loss, v)
        policy.class_absent_loss = v
    if data.day_present_gain is not None:
        v = _val_impact("day_present_gain", data.day_present_gain)
        _track_change("day_present_gain", policy.day_present_gain, v)
        policy.day_present_gain = v
    if data.day_absent_loss is not None:
        v = _val_impact("day_absent_loss", data.day_absent_loss)
        _track_change("day_absent_loss", policy.day_absent_loss, v)
        policy.day_absent_loss = v

    if data.description is not None:
        _track_change("description", policy.description, data.description)
        policy.description = data.description

    # Proportional period gains if day gains were provided without explicit period gains
    if data.day_present_gain is not None and "period_present_gain" not in data.model_fields_set:
        policy.period_present_gain = round(data.day_present_gain / 7.0, 2)
    if data.day_absent_loss is not None and "period_absent_loss" not in data.model_fields_set:
        policy.period_absent_loss = round(data.day_absent_loss / 7.0, 2)

    db.commit()
    db.refresh(policy)

    # Detailed Audit Log Entry
    details_str = "; ".join(changes) if changes else f"Policy ID {policy.id} updated (no field values changed)"
    log = AuditLog(
        user_id=current_user.id,
        action="UPDATE_ATTENDANCE_POLICY",
        target=f"Policy #{policy.id}",
        details=details_str,
    )
    db.add(log)
    db.commit()

    # Publish policy update to sync bus
    try:
        from app.services.sync_bus import sync_bus
        sync_bus.publish(entity="attendance_policy", action="UPDATE", entity_id=policy.id)
    except Exception:
        pass

    return policy


@router.get("/attendance-policy/history", response_model=List[PolicyAuditHistoryItem])
def get_attendance_policy_history(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """Retrieve chronological modification history for attendance policies."""
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.action == "UPDATE_ATTENDANCE_POLICY")
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    results = []
    for log in logs:
        user_name = log.user.username if log.user else "Administrator"
        ts_str = log.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC") if log.timestamp else ""
        results.append(PolicyAuditHistoryItem(
            id=log.id,
            user_id=log.user_id,
            user_name=user_name,
            action=log.action,
            details=log.details,
            timestamp=ts_str
        ))
    return results


@router.post("/attendance-policy/preview", response_model=AttendanceFormulaPreviewResponse)
def preview_attendance_policy_formula(
    req: AttendanceFormulaPreviewRequest
):
    """Calculates attendance for a sample student based on policy settings and returns live formula preview."""
    total = req.sample_total_periods
    pres = req.sample_present_periods
    abs_p = req.sample_absent_periods
    od = req.sample_od_periods
    unm = req.sample_unmarked_periods
    canc = req.sample_cancelled_periods

    eligible_units = float(total)
    credited_units = float(pres)

    if req.od_enabled and req.od_calculation_mode == "COUNT_AS_PRESENT":
        credited_units += od
    elif req.od_enabled and req.od_calculation_mode == "EXCLUDE_FROM_DENOMINATOR":
        eligible_units = max(0.0, eligible_units - od)

    if req.unmarked_behavior == "PRESENT":
        credited_units += unm
    elif req.unmarked_behavior in ("NOT_ENTERED", "EXCLUDED"):
        eligible_units = max(0.0, eligible_units - unm)

    if eligible_units <= 0:
        pct = 0.0
    else:
        pct = round(min(100.0, max(0.0, (credited_units / eligible_units) * 100.0)), 1)

    if pct < req.critical_threshold:
        stat = "CRITICAL"
    elif pct < req.warning_threshold:
        stat = "WARNING"
    else:
        stat = "OK"

    is_elig = pct >= req.minimum_percentage

    od_desc = {
        "COUNT_AS_PRESENT": "OD counted as Present (1.0 credit)",
        "EXCLUDE_FROM_DENOMINATOR": "OD excluded from denominator",
        "COUNT_SEPARATELY": "OD counted in denominator, separate from Present"
    }.get(req.od_calculation_mode, "OD credited")

    latex = r"\text{Attendance \%} = \min\left(100.0, \max\left(0.0, \frac{\text{Credited Units}}{\text{Total Eligible Units}} \times 100\right)\right)"
    plain = f"Attendance % = ({credited_units:.1f} Credited / {eligible_units:.1f} Eligible) * 100 = {pct:.1f}%"

    explanation = f"Sample: {pres} Present + {od} OD ({od_desc}) = {credited_units:.1f} credited out of {eligible_units:.1f} eligible periods ({pct:.1f}%). Minimum required is {req.minimum_percentage}%. Status: {stat}."

    return AttendanceFormulaPreviewResponse(
        formula_latex=latex,
        formula_plain=plain,
        calculation_mode=req.calculation_mode,
        sample_eligible_units=eligible_units,
        sample_credited_units=credited_units,
        sample_percentage=pct,
        status=stat,
        is_eligible=is_elig,
        explanation=explanation
    )


# ─────────────────────────────────────────────────────────────────────────────
# AI / Recognition Settings
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/ai", response_model=AISettingsOut)
def get_ai_settings(db: Session = Depends(get_db)):
    """
    Get AI/recognition configuration settings.
    quantized_model defaults to ON (True) — selects quantized vs full-precision model.
    """
    _ensure_defaults(db, DEFAULT_AI_SETTINGS)
    return AISettingsOut(
        quantized_model=_get_val(db, "ai.quantized_model", "true") == "true",
        recognition_threshold=float(_get_val(db, "ai.recognition_threshold", "0.45")),
        uncertain_threshold=float(_get_val(db, "ai.uncertain_threshold", "0.60")),
        min_face_size_px=int(_get_val(db, "ai.min_face_size_px", "50")),
        image_quality_threshold=float(_get_val(db, "ai.image_quality_threshold", "0.5")),
        performance_mode=_get_val(db, "ai.performance_mode", "BALANCED"),
    )


@router.put("/ai", response_model=AISettingsOut)
def update_ai_settings(
    data: AISettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    """
    Update AI/recognition settings.
    quantized_model=false selects full-precision mode (higher memory/time cost).
    """
    if data.quantized_model is not None:
        _set_val(db, "ai.quantized_model", "true" if data.quantized_model else "false")
    if data.recognition_threshold is not None:
        _set_val(db, "ai.recognition_threshold", str(data.recognition_threshold))
    if data.uncertain_threshold is not None:
        _set_val(db, "ai.uncertain_threshold", str(data.uncertain_threshold))
    if data.min_face_size_px is not None:
        _set_val(db, "ai.min_face_size_px", str(data.min_face_size_px))
    if data.image_quality_threshold is not None:
        _set_val(db, "ai.image_quality_threshold", str(data.image_quality_threshold))
    if data.performance_mode is not None:
        valid = ["BALANCED", "ACCURACY", "SPEED"]
        if data.performance_mode not in valid:
            raise HTTPException(400, detail=f"performance_mode must be one of {valid}")
        _set_val(db, "ai.performance_mode", data.performance_mode)

    log = AuditLog(
        user_id=current_user.id,
        action="UPDATE_AI_SETTINGS",
        details="AI settings updated",
    )
    db.add(log)
    db.commit()

    return get_ai_settings(db)


# ─────────────────────────────────────────────────────────────────────────────
# Audit Log Viewer
# ─────────────────────────────────────────────────────────────────────────────

@audit_router.get("", response_model=List[AuditLogOut])
def get_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    action: Optional[str] = Query(None, description="Filter by action type"),
    db: Session = Depends(get_db)
):
    """Paginated audit log viewer for admins."""
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action.upper())
    logs = query.order_by(AuditLog.timestamp.desc(), AuditLog.id.desc()).offset(skip).limit(limit).all()

    result = []
    for log in logs:
        actor = log.user.username if log.user else (f"User #{log.user_id}" if log.user_id else "system")
        result.append(AuditLogOut(
            id=log.id,
            actor=actor,
            action=log.action,
            target=log.target,
            details=log.details,
            ip_address=log.ip_address,
            timestamp=normalize_utc_datetime(log.timestamp).isoformat() if log.timestamp else None,
        ))
    return result
