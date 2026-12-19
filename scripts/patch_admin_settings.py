import os

with open("app/api/admin_settings.py", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update imports
import_old = """from app.schemas.policy import (
    AttendancePolicyOut, AttendancePolicyUpdate,
    AuthSettingsOut, AuthSettingsUpdate,
    AISettingsOut, AISettingsUpdate,
    SystemSettingOut, SystemSettingUpdate,
    AuditLogOut,
)"""

import_new = """from app.schemas.policy import (
    AttendancePolicyOut, AttendancePolicyUpdate,
    AuthSettingsOut, AuthSettingsUpdate,
    AISettingsOut, AISettingsUpdate,
    SystemSettingOut, SystemSettingUpdate,
    AuditLogOut,
    PolicyAuditHistoryItem,
    AttendanceFormulaPreviewRequest, AttendanceFormulaPreviewResponse,
)"""

# 2. Update update_attendance_policy and add history/preview endpoints
policy_old = """@router.put("/attendance-policy", response_model=AttendancePolicyOut)
def update_attendance_policy(
    data: AttendancePolicyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    \"\"\"Update the active attendance policy configuration.\"\"\"
    policy = get_active_policy(db)

    valid_units = ["PERIOD", "HOUR"]
    valid_unmarked = ["PRESENT", "ABSENT", "NOT_ENTERED", "EXCLUDED"]
    valid_od_modes = ["COUNT_AS_PRESENT", "EXCLUDE_FROM_DENOMINATOR", "COUNT_SEPARATELY"]
    valid_leave = ["ABSENT", "EXCLUDED"]

    valid_calc_modes = ["RECORD_BASED", "IMPACT_BASED"]

    if data.calculation_unit is not None:
        if data.calculation_unit not in valid_units:
            raise HTTPException(400, detail=f"calculation_unit must be one of {valid_units}")
        policy.calculation_unit = data.calculation_unit
    if data.minimum_percentage is not None:
        policy.minimum_percentage = data.minimum_percentage
    if data.warning_threshold is not None:
        policy.warning_threshold = data.warning_threshold
    if data.critical_threshold is not None:
        policy.critical_threshold = data.critical_threshold
    if data.unmarked_behavior is not None:
        if data.unmarked_behavior not in valid_unmarked:
            raise HTTPException(400, detail=f"unmarked_behavior must be one of {valid_unmarked}")
        policy.unmarked_behavior = data.unmarked_behavior
    if data.exclude_no_class is not None:
        policy.exclude_no_class = data.exclude_no_class
    if data.exclude_suspended is not None:
        policy.exclude_suspended = data.exclude_suspended
    if data.exclude_timetable_not_set is not None:
        policy.exclude_timetable_not_set = data.exclude_timetable_not_set
    if data.od_enabled is not None:
        policy.od_enabled = data.od_enabled
    if data.od_faculty_can_mark is not None:
        policy.od_faculty_can_mark = data.od_faculty_can_mark
    if data.od_require_reason is not None:
        policy.od_require_reason = data.od_require_reason
    if data.od_require_approval is not None:
        policy.od_require_approval = data.od_require_approval
    if data.od_allow_retroactive is not None:
        policy.od_allow_retroactive = data.od_allow_retroactive
    if data.od_allow_multiple_periods is not None:
        policy.od_allow_multiple_periods = data.od_allow_multiple_periods
    if data.od_calculation_mode is not None:
        if data.od_calculation_mode not in valid_od_modes:
            raise HTTPException(400, detail=f"od_calculation_mode must be one of {valid_od_modes}")
        policy.od_calculation_mode = data.od_calculation_mode
    if data.leave_calculation_mode is not None:
        if data.leave_calculation_mode not in valid_leave:
            raise HTTPException(400, detail=f"leave_calculation_mode must be one of {valid_leave}")
        policy.leave_calculation_mode = data.leave_calculation_mode
    if "calculation_mode" in data.model_fields_set:
        if data.calculation_mode not in valid_calc_modes:
            raise HTTPException(400, detail=f"calculation_mode must be one of {valid_calc_modes}")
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
        policy.period_present_gain = _val_impact("period_present_gain", data.period_present_gain)
    if data.period_absent_loss is not None:
        policy.period_absent_loss = _val_impact("period_absent_loss", data.period_absent_loss)
    if data.class_present_gain is not None:
        policy.class_present_gain = _val_impact("class_present_gain", data.class_present_gain)
    if data.class_absent_loss is not None:
        policy.class_absent_loss = _val_impact("class_absent_loss", data.class_absent_loss)
    if data.day_present_gain is not None:
        policy.day_present_gain = _val_impact("day_present_gain", data.day_present_gain)
    if data.day_absent_loss is not None:
        policy.day_absent_loss = _val_impact("day_absent_loss", data.day_absent_loss)

    if data.description is not None:
        policy.description = data.description

    db.commit()
    db.refresh(policy)

    # Audit log
    log = AuditLog(
        user_id=current_user.id,
        action="UPDATE_ATTENDANCE_POLICY",
        details=f"Policy ID {policy.id} updated",
    )
    db.add(log)
    db.commit()

    return policy"""

policy_new = """@router.put("/attendance-policy", response_model=AttendancePolicyOut)
def update_attendance_policy(
    data: AttendancePolicyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    \"\"\"Update the active attendance policy configuration with full validation and change auditing.\"\"\"
    policy = get_active_policy(db)

    valid_units = ["PERIOD", "HOUR"]
    valid_unmarked = ["PRESENT", "ABSENT", "NOT_ENTERED", "EXCLUDED"]
    valid_od_modes = ["COUNT_AS_PRESENT", "EXCLUDE_FROM_DENOMINATOR", "COUNT_SEPARATELY"]
    valid_leave = ["ABSENT", "EXCLUDED"]
    valid_calc_modes = ["RECORD_BASED", "IMPACT_BASED"]

    # Threshold Validation
    target_min = data.minimum_percentage if data.minimum_percentage is not None else policy.minimum_percentage
    target_warn = data.warning_threshold if data.warning_threshold is not None else policy.warning_threshold
    target_crit = data.critical_threshold if data.critical_threshold is not None else policy.critical_threshold

    if target_min is not None and not (0.0 <= target_min <= 100.0):
        raise HTTPException(400, detail="minimum_percentage must be between 0.0% and 100.0%")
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

    if "calculation_mode" in data.model_fields_set and data.calculation_mode is not None:
        if data.calculation_mode not in valid_calc_modes:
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

    return policy


@router.get("/attendance-policy/history", response_model=List[PolicyAuditHistoryItem])
def get_attendance_policy_history(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    \"\"\"Retrieve chronological modification history for attendance policies.\"\"\"
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.action == "UPDATE_ATTENDANCE_POLICY")
        .order_by(AuditLog.timestamp.desc())
        .limit(limit)
        .all()
    )
    results = []
    for log in logs:
        user_name = log.user.full_name if (log.user and log.user.full_name) else (log.user.username if log.user else "Administrator")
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
    \"\"\"Calculates attendance for a sample student based on policy settings and returns live formula preview.\"\"\"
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

    latex = r"\\text{Attendance \\%} = \\min\\left(100.0, \\max\\left(0.0, \\frac{\\text{Credited Units}}{\\text{Total Eligible Units}} \\times 100\\right)\\right)"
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
    )"""

# Normalize
c_norm = content.replace("\r\n", "\n")
im_old = import_old.replace("\r\n", "\n")
im_new = import_new.replace("\r\n", "\n")
p_old = policy_old.replace("\r\n", "\n")
p_new = policy_new.replace("\r\n", "\n")

if im_old in c_norm and p_old in c_norm:
    c_norm = c_norm.replace(im_old, im_new)
    c_norm = c_norm.replace(p_old, p_new)
    if "\r\n" in content:
        c_norm = c_norm.replace("\n", "\r\n")
    with open("app/api/admin_settings.py", "w", encoding="utf-8") as f:
        f.write(c_norm)
    print("SUCCESS: app/api/admin_settings.py patched")
else:
    print(f"ERROR: match failed. im_old in c: {im_old in c_norm}, p_old in c: {p_old in c_norm}")
