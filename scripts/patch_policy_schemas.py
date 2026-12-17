import os

with open("app/schemas/policy.py", "r", encoding="utf-8") as f:
    content = f.read()

target = """class AttendancePolicyUpdate(BaseModel):
    calculation_unit: Optional[str] = None
    minimum_percentage: Optional[float] = None
    warning_threshold: Optional[float] = None
    critical_threshold: Optional[float] = None
    unmarked_behavior: Optional[str] = None
    exclude_no_class: Optional[bool] = None
    exclude_suspended: Optional[bool] = None
    exclude_timetable_not_set: Optional[bool] = None
    od_enabled: Optional[bool] = None
    od_faculty_can_mark: Optional[bool] = None
    od_require_reason: Optional[bool] = None
    od_require_approval: Optional[bool] = None
    od_allow_retroactive: Optional[bool] = None
    od_allow_multiple_periods: Optional[bool] = None
    od_calculation_mode: Optional[str] = None
    leave_calculation_mode: Optional[str] = None
    calculation_mode: Optional[str] = None
    period_present_gain: Optional[float] = None
    period_absent_loss: Optional[float] = None
    class_present_gain: Optional[float] = None
    class_absent_loss: Optional[float] = None
    day_present_gain: Optional[float] = None
    day_absent_loss: Optional[float] = None
    description: Optional[str] = None"""

addition = target + """


class PolicyAuditHistoryItem(BaseModel):
    id: int
    user_id: Optional[int] = None
    user_name: Optional[str] = None
    action: str
    details: Optional[str] = None
    timestamp: str

    class Config:
        from_attributes = True


class AttendanceFormulaPreviewRequest(BaseModel):
    calculation_mode: str = "RECORD_BASED"
    calculation_unit: str = "PERIOD"
    minimum_percentage: float = 75.0
    warning_threshold: float = 75.0
    critical_threshold: float = 65.0
    od_calculation_mode: str = "COUNT_AS_PRESENT"
    od_enabled: bool = True
    unmarked_behavior: str = "NOT_ENTERED"
    exclude_no_class: bool = True
    exclude_suspended: bool = True
    sample_total_periods: int = 60
    sample_present_periods: int = 50
    sample_absent_periods: int = 8
    sample_od_periods: int = 2
    sample_unmarked_periods: int = 0
    sample_cancelled_periods: int = 4


class AttendanceFormulaPreviewResponse(BaseModel):
    formula_latex: str
    formula_plain: str
    calculation_mode: str
    sample_eligible_units: float
    sample_credited_units: float
    sample_percentage: float
    status: str
    is_eligible: bool
    explanation: str"""

# Normalize
c_norm = content.replace("\r\n", "\n")
t_norm = target.replace("\r\n", "\n")
a_norm = addition.replace("\r\n", "\n")

if t_norm in c_norm:
    c_new = c_norm.replace(t_norm, a_norm)
    if "\r\n" in content:
        c_new = c_new.replace("\n", "\r\n")
    with open("app/schemas/policy.py", "w", encoding="utf-8") as f:
        f.write(c_new)
    print("SUCCESS: app/schemas/policy.py patched")
else:
    print("ERROR: Target block not found in app/schemas/policy.py")
