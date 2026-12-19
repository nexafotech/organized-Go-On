"""
M4: AttendancePolicyEngine

Centralized, configurable attendance calculation engine.
All attendance percentage calculations MUST go through this engine.
Do NOT hard-code 75%, OD=PRESENT, or any policy values in business logic.
All rules come from the active AttendancePolicy in the database.
"""

from datetime import datetime
import math
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func as sa_func

from app.models.policy import AttendancePolicy, SystemSetting
from app.models.attendance import AttendanceRecord, ClassSession, AttendanceStatus, SessionStatus
from app.models.academic import TimetableEntry, FacultyAssignment, ClassSection, Subject, Period
from app.models.student import Student


def get_active_policy(db: Session) -> AttendancePolicy:
    """
    Returns the active AttendancePolicy from DB.
    If none exists, creates and returns sensible defaults.
    """
    policy = db.query(AttendancePolicy).filter(AttendancePolicy.is_active == True).first()
    if policy is None:
        # Auto-create default policy on first use
        policy = AttendancePolicy(
            calculation_unit="PERIOD",
            minimum_percentage=75.0,
            warning_threshold=75.0,
            critical_threshold=65.0,
            unmarked_behavior="NOT_ENTERED",
            exclude_no_class=True,
            exclude_suspended=True,
            exclude_timetable_not_set=True,
            od_enabled=True,
            od_faculty_can_mark=True,
            od_require_reason=False,
            od_require_approval=False,
            od_allow_retroactive=False,
            od_allow_multiple_periods=True,
            od_calculation_mode="COUNT_AS_PRESENT",
            leave_calculation_mode="ABSENT",
            calculation_mode="RECORD_BASED",
            period_present_gain=1.43,
            period_absent_loss=1.43,
            class_present_gain=1.00,
            class_absent_loss=1.00,
            day_present_gain=10.0,
            day_absent_loss=10.0,
            description="Default policy (auto-created)",
            is_active=True,
        )
        db.add(policy)
        db.commit()
        db.refresh(policy)
    else:
        # Self-healing: repair corrupted, empty, or invalid calculation_mode
        if policy.calculation_mode not in ("RECORD_BASED", "IMPACT_BASED"):
            policy.calculation_mode = "RECORD_BASED"
            db.commit()
            db.refresh(policy)
    return policy


def get_system_setting(db: Session, key: str, default: str = "") -> str:
    """Get a system setting value by key, returning default if not set."""
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if setting is None:
        return default
    return setting.value


def _status_counts(records: List[AttendanceRecord], policy: AttendancePolicy) -> Dict[str, int]:
    """
    Processes a list of attendance records and returns aggregated counts
    according to the active policy.
    """
    total = 0
    present = 0
    absent = 0
    od = 0
    uncertain = 0
    not_entered = 0
    excluded = 0

    for rec in records:
        s = rec.status

        # Handle statuses that are excluded from denominator
        if s == AttendanceStatus.NO_CLASS and policy.exclude_no_class:
            excluded += 1
            continue
        if s == AttendanceStatus.SUSPENDED and policy.exclude_suspended:
            excluded += 1
            continue
        if s == AttendanceStatus.NOT_ENTERED:
            ub = policy.unmarked_behavior
            if ub == "PRESENT":
                total += 1
                present += 1
            elif ub == "ABSENT":
                total += 1
                absent += 1
            elif ub == "EXCLUDED":
                excluded += 1
            else:  # NOT_ENTERED — keep separate and exclude from denominator
                not_entered += 1
                excluded += 1
            continue

        if s == AttendanceStatus.OD:
            od += 1
            mode = policy.od_calculation_mode
            if mode == "COUNT_AS_PRESENT":
                total += 1
                present += 1  # OD counts as present in percentage
            elif mode == "EXCLUDE_FROM_DENOMINATOR":
                excluded += 1
            else:  # COUNT_SEPARATELY
                total += 1  # counts toward denominator but not present
            continue

        if s == AttendanceStatus.PRESENT:
            total += 1
            present += 1
        elif s == AttendanceStatus.ABSENT:
            total += 1
            absent += 1
        elif s == AttendanceStatus.UNCERTAIN:
            total += 1
            uncertain += 1

    pure_present = max(0, present - od) if policy.od_calculation_mode == "COUNT_AS_PRESENT" else present

    return {
        "total": total,
        "present": present,
        "pure_present": pure_present,
        "absent": absent,
        "od": od,
        "uncertain": uncertain,
        "not_entered": not_entered,
        "excluded": excluded,
    }


def status_counts_from_map(status_count_map: Dict[AttendanceStatus, int], policy: AttendancePolicy) -> Dict[str, int]:
    """Computes identical _status_counts aggregates from SQL GROUP BY (status, count) rows."""
    total = 0
    present = 0
    pure_present = 0
    absent = 0
    od = 0
    uncertain = 0
    not_entered = 0
    excluded = 0

    for s, cnt in status_count_map.items():
        if not cnt:
            continue
        if s == AttendanceStatus.NO_CLASS and policy.exclude_no_class:
            excluded += cnt
            continue
        if s == AttendanceStatus.SUSPENDED and policy.exclude_suspended:
            excluded += cnt
            continue
        if s == AttendanceStatus.NOT_ENTERED:
            ub = policy.unmarked_behavior
            if ub == "PRESENT":
                total += cnt
                present += cnt
            elif ub == "ABSENT":
                total += cnt
                absent += cnt
            elif ub == "EXCLUDED":
                excluded += cnt
            else:
                not_entered += cnt
                excluded += cnt
            continue
        if s == AttendanceStatus.OD:
            od += cnt
            mode = policy.od_calculation_mode
            if mode == "COUNT_AS_PRESENT":
                total += cnt
                present += cnt
            elif mode == "EXCLUDE_FROM_DENOMINATOR":
                excluded += cnt
            else:
                total += cnt
            continue
        if s == AttendanceStatus.PRESENT:
            total += cnt
            present += cnt
            pure_present += cnt
        elif s == AttendanceStatus.ABSENT:
            total += cnt
            absent += cnt
        elif s == AttendanceStatus.UNCERTAIN:
            total += cnt
            uncertain += cnt

    return {
        "total": total,
        "present": present,
        "pure_present": pure_present,
        "absent": absent,
        "od": od,
        "uncertain": uncertain,
        "not_entered": not_entered,
        "excluded": excluded,
    }


def _safe_percentage(present: float, total: float) -> float:
    """Calculate percentage safely, returning 0.0 if total is 0, clamped between 0.0 and 100.0."""
    if total <= 0:
        return 0.0
    pct = (present / total) * 100.0
    return round(min(100.0, max(0.0, pct)), 2)


def derive_daily_half_day_status(
    records: List[Any],
    policy: AttendancePolicy,
    scheduled_morning_count: int = 4,
    scheduled_afternoon_count: int = 3
) -> Dict[str, Any]:
    """
    Derives morning, afternoon, and overall daily attendance status.
    - Morning: P1, P2, P3, P4 (applicable count: scheduled_morning_count, default 4)
    - Lunch Break: 12:50 PM - 01:40 PM (excluded from calculation & denominator)
    - Afternoon: P5, P6, P7 (applicable count: scheduled_afternoon_count, default 3)
    """
    morning_records = []
    afternoon_records = []

    for r in records:
        pnum = None
        status = None
        od_reason = None
        if isinstance(r, dict):
            pnum = r.get("period_number")
            status = r.get("status")
            od_reason = r.get("od_reason")
        elif hasattr(r, "session") and r.session and r.session.timetable_entry and r.session.timetable_entry.period:
            pnum = r.session.timetable_entry.period.period_number
            status = r.status.value if hasattr(r.status, "value") else str(r.status)
            od_reason = getattr(r, "od_reason", None)
        elif hasattr(r, "period_number"):
            pnum = getattr(r, "period_number")
            status = r.status.value if hasattr(r.status, "value") else str(r.status)
            od_reason = getattr(r, "od_reason", None)

        if pnum in (1, 2, 3, 4):
            morning_records.append({"period_number": pnum, "status": status, "od_reason": od_reason})
        elif pnum in (5, 6, 7):
            afternoon_records.append({"period_number": pnum, "status": status, "od_reason": od_reason})

    def eval_half(half_recs, scheduled_count):
        present = 0
        absent = 0
        od = 0
        not_entered = 0
        for hr in half_recs:
            st = hr["status"]
            if st == "PRESENT":
                present += 1
            elif st == "OD":
                od += 1
                if policy.od_calculation_mode == "COUNT_AS_PRESENT":
                    present += 1
            elif st == "ABSENT":
                absent += 1
            else:
                not_entered += 1

        total_marked = present + absent + (od if policy.od_calculation_mode != "COUNT_AS_PRESENT" else 0)
        if scheduled_count <= 0 or total_marked == 0:
            status_str = "NOT ENTERED"
        elif od > 0 and (present - (od if policy.od_calculation_mode == "COUNT_AS_PRESENT" else 0)) == 0 and absent == 0:
            status_str = "OD"
        elif present > 0 and absent == 0:
            # All marked periods in this half are Present/OD so far (no absences recorded)
            status_str = "PRESENT"
        else:
            # Mixed Present/Absent or all Absent: evaluate against 50% threshold
            threshold = max(1, math.ceil(scheduled_count / 2.0))
            if present >= threshold:
                status_str = "PRESENT"
            elif present == 0 and absent > 0:
                status_str = "ABSENT"
            else:
                status_str = "PARTIAL"

        summary_label = (
            f"{present}/{scheduled_count} applicable periods marked Present"
            if scheduled_count > 0
            else "No classes scheduled"
        )
        return {
            "marked_present": present,
            "marked_absent": absent,
            "marked_od": od,
            "applicable_periods": scheduled_count,
            "status": status_str,
            "text": summary_label
        }

    m_eval = eval_half(morning_records, scheduled_morning_count)
    a_eval = eval_half(afternoon_records, scheduled_afternoon_count)

    # Overall Daily Result
    m_stat = m_eval["status"]
    a_stat = a_eval["status"]

    if scheduled_morning_count > 0 and scheduled_afternoon_count == 0:
        if m_stat == "NOT ENTERED":
            daily_result = "NOT ENTERED"
        elif m_stat == "PRESENT":
            daily_result = "FULL DAY PRESENT"
        elif m_stat == "ABSENT":
            daily_result = "FULL DAY ABSENT"
        elif m_stat == "OD":
            daily_result = "FULL DAY ON-DUTY"
        else:
            daily_result = "PARTIAL / MIXED"
    elif scheduled_afternoon_count > 0 and scheduled_morning_count == 0:
        if a_stat == "NOT ENTERED":
            daily_result = "NOT ENTERED"
        elif a_stat == "PRESENT":
            daily_result = "FULL DAY PRESENT"
        elif a_stat == "ABSENT":
            daily_result = "FULL DAY ABSENT"
        elif a_stat == "OD":
            daily_result = "FULL DAY ON-DUTY"
        else:
            daily_result = "PARTIAL / MIXED"
    elif m_stat == "NOT ENTERED" and a_stat == "NOT ENTERED":
        daily_result = "NOT ENTERED"
    elif m_stat == "OD" and a_stat == "OD":
        daily_result = "FULL DAY ON-DUTY"
    elif (m_stat == "OD" and a_stat == "PRESENT") or (m_stat == "PRESENT" and a_stat == "OD"):
        daily_result = "FULL DAY PRESENT (ON-DUTY)"
    elif m_stat == "PRESENT" and a_stat == "PRESENT":
        daily_result = "FULL DAY PRESENT"
    elif m_stat == "ABSENT" and a_stat == "ABSENT":
        daily_result = "FULL DAY ABSENT"
    elif m_stat == "PRESENT" and a_stat == "NOT ENTERED":
        daily_result = "HALF DAY PRESENT (MORNING)"
    elif m_stat == "NOT ENTERED" and a_stat == "PRESENT":
        daily_result = "HALF DAY PRESENT (AFTERNOON)"
    elif m_stat == "OD" and a_stat == "NOT ENTERED":
        daily_result = "HALF DAY ON-DUTY (MORNING)"
    elif m_stat == "NOT ENTERED" and a_stat == "OD":
        daily_result = "HALF DAY ON-DUTY (AFTERNOON)"
    elif m_stat == "ABSENT" and a_stat == "NOT ENTERED":
        daily_result = "HALF DAY ABSENT (MORNING)"
    elif m_stat == "NOT ENTERED" and a_stat == "ABSENT":
        daily_result = "HALF DAY ABSENT (AFTERNOON)"
    elif (m_stat == "PRESENT" and a_stat == "ABSENT") or (m_stat == "ABSENT" and a_stat == "PRESENT"):
        daily_result = "HALF DAY PRESENT"
    elif (m_stat == "OD" and a_stat == "ABSENT") or (m_stat == "ABSENT" and a_stat == "OD"):
        daily_result = "HALF DAY ON-DUTY"
    elif m_stat == "PARTIAL" or a_stat == "PARTIAL":
        daily_result = "PARTIAL / MIXED"
    else:
        daily_result = "PARTIAL / MIXED"

    return {
        "morning": {
            "periods": "P1-P4",
            "present_count": m_eval["marked_present"],
            "applicable_count": scheduled_morning_count,
            "summary_text": m_eval["text"],
            "status": m_stat,
        },
        "afternoon": {
            "periods": "P5-P7",
            "present_count": a_eval["marked_present"],
            "applicable_count": scheduled_afternoon_count,
            "summary_text": a_eval["text"],
            "status": a_stat,
        },
        "lunch": {
            "interval": "12:50 PM - 01:40 PM",
            "status": "Not counted",
            "counted": False
        },
        "daily_result": daily_result
    }


def _calculate_impact_based_percentage(
    records: List[AttendanceRecord],
    policy: AttendancePolicy,
    db: Optional[Session] = None,
    student_class_id: Optional[int] = None,
    tt_count_cache: Optional[Dict[Tuple[int, str], int]] = None,
) -> float:
    """
    Calculates attendance percentage using policy-configured impact values.
    Hierarchical evaluation: Day level -> Session level -> Period level.
    Prevents double-counting across levels.
    Baseline starting percentage is 100.0%.
    """
    if not records:
        return 0.0

    # Filter out excluded records
    valid_records = []
    for rec in records:
        s = rec.status
        if s == AttendanceStatus.NO_CLASS and policy.exclude_no_class:
            continue
        if s == AttendanceStatus.SUSPENDED and policy.exclude_suspended:
            continue
        if s == AttendanceStatus.NOT_ENTERED and policy.unmarked_behavior == "EXCLUDED":
            continue
        if s == AttendanceStatus.OD and policy.od_calculation_mode == "EXCLUDE_FROM_DENOMINATOR":
            continue
        valid_records.append(rec)

    if not valid_records:
        return 0.0

    # Group valid records by date
    records_by_date: Dict[str, List[AttendanceRecord]] = {}
    for rec in valid_records:
        d = rec.session.date if rec.session else "UNKNOWN"
        if d not in records_by_date:
            records_by_date[d] = []
        records_by_date[d].append(rec)

    def is_present(rec: AttendanceRecord) -> bool:
        if rec.status == AttendanceStatus.PRESENT:
            return True
        if rec.status == AttendanceStatus.OD and policy.od_calculation_mode == "COUNT_AS_PRESENT":
            return True
        if rec.status == AttendanceStatus.NOT_ENTERED and policy.unmarked_behavior == "PRESENT":
            return True
        return False

    def is_absent(rec: AttendanceRecord) -> bool:
        if rec.status == AttendanceStatus.ABSENT:
            return True
        if rec.status == AttendanceStatus.NOT_ENTERED and policy.unmarked_behavior == "ABSENT":
            return True
        return False

    # Retrieve student's class_id if available to check timetable scheduled periods per day
    class_id = student_class_id
    first_rec = valid_records[0]
    if class_id is None:
        if hasattr(first_rec, "student") and first_rec.student:
            class_id = first_rec.student.class_id
        elif db and hasattr(first_rec, "student_id"):
            st = db.query(Student).filter(Student.id == first_rec.student_id).first()
            if st:
                class_id = st.class_id

    current_pct = 100.0

    # Evaluate chronologically by date
    sorted_dates = sorted(records_by_date.keys())
    for d in sorted_dates:
        day_recs = records_by_date[d]
        if not day_recs:
            continue

        # Determine scheduled period count for date d from cache or DB
        scheduled_count = len(day_recs)
        if class_id and d != "UNKNOWN":
            try:
                dow = datetime.strptime(d, "%Y-%m-%d").strftime("%A")
                cache_key = (class_id, dow.lower())
                if tt_count_cache is not None and cache_key in tt_count_cache:
                    tt_count = tt_count_cache[cache_key]
                elif db:
                    tt_count = db.query(TimetableEntry).join(FacultyAssignment).filter(
                        FacultyAssignment.class_id == class_id,
                        func.lower(TimetableEntry.day_of_week) == dow.lower()
                    ).count()
                    if tt_count_cache is not None:
                        tt_count_cache[cache_key] = tt_count
                else:
                    tt_count = 0
                if tt_count > 0:
                    scheduled_count = tt_count
            except Exception:
                pass

        pres_count = sum(1 for r in day_recs if is_present(r))
        abs_count = sum(1 for r in day_recs if is_absent(r))
        total_valid = len(day_recs)

        day_impact = 0.0
        if total_valid > 0:
            if pres_count == total_valid:
                day_impact += policy.day_present_gain
            elif abs_count == total_valid:
                day_impact -= policy.day_absent_loss
            else:
                p_gain = policy.period_present_gain or round(policy.day_present_gain / max(1, scheduled_count), 2)
                p_loss = policy.period_absent_loss or round(policy.day_absent_loss / max(1, scheduled_count), 2)
                day_impact += (pres_count * p_gain) - (abs_count * p_loss)

        # Apply day impact to running percentage and clamp strictly between 0.0 and 100.0
        current_pct = max(0.0, min(100.0, current_pct + day_impact))

    return round(current_pct, 2)


class AttendancePolicyEngine:
    """
    Centralized attendance calculation engine.
    Use this class for ALL attendance percentage calculations.
    """

    def __init__(self, db: Session):
        self.db = db
        self.policy = get_active_policy(db)
        self._cached_active_holidays = None
        self._holiday_exempt_cache: Dict[Tuple[str, Optional[str], int], bool] = {}
        self._date_dow_cache: Dict[str, str] = {}

    def _is_slot_holiday_exempt(self, date_str: str, department: Optional[str], period_number: int) -> bool:
        """Evaluates slot holiday exemption once per (date, dept, period) per engine instance."""
        cache_key = (date_str, department, period_number)
        cached = self._holiday_exempt_cache.get(cache_key)
        if cached is not None:
            return cached
        from app.models.holiday import Holiday, HolidayStatus
        from app.services.holiday_service import HolidayService
        if self._cached_active_holidays is None:
            self._cached_active_holidays = (
                self.db.query(Holiday)
                .filter(Holiday.status == HolidayStatus.ACTIVE)
                .all()
            )
        is_exempt, _ = HolidayService.match_slot_holiday_exempt(
            self._cached_active_holidays,
            date_str=date_str,
            department=department,
            period_number=period_number,
        )
        self._holiday_exempt_cache[cache_key] = is_exempt
        return is_exempt

    def _insert_dedup_record(
        self,
        dedup_map: Dict[Tuple[str, int], Dict[str, Any]],
        rec: AttendanceRecord,
        department: Optional[str],
    ) -> None:
        """Inserts a non-exempt record into dedup_map, keeping the highest-priority session."""
        sess = rec.session
        tt = sess.timetable_entry if sess else None
        period = tt.period if tt else None
        p_num = period.period_number if period else None
        if not p_num or p_num <= 0:
            return
        date_str = sess.date
        if self._is_slot_holiday_exempt(date_str, department, p_num):
            return
        actual_dow = self._date_dow_cache.get(date_str)
        if actual_dow is None:
            try:
                actual_dow = datetime.strptime(date_str, "%Y-%m-%d").strftime("%A")
            except Exception:
                actual_dow = ""
            self._date_dow_cache[date_str] = actual_dow
        day_matches = (tt.day_of_week.lower() == actual_dow.lower()) if tt and tt.day_of_week else False
        is_completed = (sess.status == SessionStatus.COMPLETED)
        score = (1 if day_matches else 0, 1 if is_completed else 0, sess.id)
        key = (date_str, p_num)
        if key not in dedup_map or score > dedup_map[key]["score"]:
            dedup_map[key] = {"record": rec, "score": score}

    def _get_valid_student_attendance_records(self, student_id: int) -> List[AttendanceRecord]:
        """
        Retrieves all valid attendance records for a student, strictly filtered to:
        1. Sessions with a valid timetable_entry_id.
        2. Non-cancelled sessions (status != SessionStatus.CANCELLED).
        3. Deduplicated so that for any (date, period_number) slot, at most one authoritative
           record is counted (preferring completed sessions, matching day of week, and latest session).
        """
        from sqlalchemy.orm import joinedload
        raw_records = (
            self.db.query(AttendanceRecord)
            .options(
                joinedload(AttendanceRecord.session)
                .joinedload(ClassSession.timetable_entry)
                .joinedload(TimetableEntry.period)
            )
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .join(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(
                AttendanceRecord.student_id == student_id,
                ClassSession.timetable_entry_id.isnot(None),
                ClassSession.status != SessionStatus.CANCELLED,
            )
            .order_by(ClassSession.date.asc(), ClassSession.id.asc())
            .all()
        )

        dedup_map: Dict[Tuple[str, int], Dict[str, Any]] = {}
        student = self.db.query(Student.department).filter(Student.id == student_id).first()
        student_dept = student[0] if student else None

        for rec in raw_records:
            self._insert_dedup_record(dedup_map, rec, student_dept)

        sorted_items = sorted(
            dedup_map.values(),
            key=lambda item: (
                item["record"].session.date,
                item["record"].session.timetable_entry.period.period_number
            )
        )
        return [item["record"] for item in sorted_items]

    def calculate_students_attendance_batch(
        self,
        student_ids: List[int],
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        include_recovery: bool = True,
    ) -> Dict[int, Dict[str, Any]]:
        """
        High-performance batch calculation of attendance for multiple students.
        Uses grouped SQL aggregation whenever no active holiday or duplicate
        (student_id, date, period_number) slot exists in RECORD_BASED mode, and
        otherwise deduplicates identically to calculate_student_attendance.
        Optional date_from/date_to filters within a bounded reporting window.
        """
        if not student_ids:
            return {}

        from types import SimpleNamespace
        from app.models.holiday import Holiday, HolidayStatus

        calc_mode = getattr(self.policy, "calculation_mode", "RECORD_BASED")
        min_req = self.policy.minimum_percentage

        student_meta = (
            self.db.query(Student.id, Student.department, Student.class_id)
            .filter(Student.id.in_(student_ids))
            .all()
        )
        student_depts = {s.id: s.department for s in student_meta}
        student_class_ids = {s.id: s.class_id for s in student_meta if s.class_id}

        class_avg_per_day: Dict[int, float] = {}
        tt_count_cache: Dict[Tuple[int, str], int] = {}
        if include_recovery or calc_mode == "IMPACT_BASED":
            distinct_cids = list(set(student_class_ids.values()))
            if distinct_cids:
                tt_rows = (
                    self.db.query(FacultyAssignment.class_id, TimetableEntry.day_of_week)
                    .join(TimetableEntry, TimetableEntry.assignment_id == FacultyAssignment.id)
                    .filter(FacultyAssignment.class_id.in_(distinct_cids))
                    .all()
                )
                by_cid: Dict[int, List[str]] = {}
                for cid, dow in tt_rows:
                    by_cid.setdefault(cid, []).append(dow)
                    if dow:
                        k = (cid, dow.lower())
                        tt_count_cache[k] = tt_count_cache.get(k, 0) + 1
                for cid, dows in by_cid.items():
                    class_avg_per_day[cid] = len(dows) / max(1, len(set(dows)))

        def _finalize_student(sid: int, counts: Dict[str, int], raw_pct: float, pct: float, has_recs: bool) -> Dict[str, Any]:
            attendance_status = "NO_DATA"
            if counts["total"] > 0 or has_recs:
                if raw_pct < self.policy.critical_threshold:
                    attendance_status = "CRITICAL"
                elif raw_pct < self.policy.warning_threshold:
                    attendance_status = "WARNING"
                else:
                    attendance_status = "OK"
            if include_recovery:
                cid = student_class_ids.get(sid)
                avg_per_day = class_avg_per_day.get(cid) if cid else None
                recovery = self.calculate_future_recovery(
                    sid, pct, counts, avg_periods_per_day=avg_per_day
                )
            else:
                recovery = {}
            return {
                "student_id": sid,
                **counts,
                "percentage": pct,
                "raw_percentage": raw_pct,
                "calculation_mode": calc_mode,
                "status": attendance_status,
                "minimum_required": min_req,
                "warning_threshold": self.policy.warning_threshold,
                "critical_threshold": self.policy.critical_threshold,
                **recovery,
            }

        # Fast path: grouped SQL aggregation when RECORD_BASED and neither active holidays
        # nor duplicate session slots exist.
        if calc_mode != "IMPACT_BASED":
            from sqlalchemy import or_
            has_active_holidays = (
                self.db.query(Holiday.id).filter(Holiday.status == HolidayStatus.ACTIVE).first() is not None
            )
            if not has_active_holidays:
                sess_dupe_q = (
                    self.db.query(ClassSession.date)
                    .join(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
                    .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                    .join(Period, TimetableEntry.period_id == Period.id)
                    .filter(
                        ClassSession.status != SessionStatus.CANCELLED,
                        Period.period_number.isnot(None),
                        Period.period_number > 0,
                    )
                )
                if date_from:
                    sess_dupe_q = sess_dupe_q.filter(ClassSession.date >= date_from)
                if date_to:
                    sess_dupe_q = sess_dupe_q.filter(ClassSession.date <= date_to)
                has_dupes = (
                    sess_dupe_q.group_by(FacultyAssignment.class_id, ClassSession.date, Period.period_number)
                    .having(sa_func.count(ClassSession.id) > 1)
                    .first()
                    is not None
                )
                if not has_dupes:
                    bad_sess_ids = [
                        r[0]
                        for r in self.db.query(ClassSession.id)
                        .outerjoin(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
                        .outerjoin(Period, TimetableEntry.period_id == Period.id)
                        .filter(
                            or_(
                                ClassSession.timetable_entry_id.is_(None),
                                ClassSession.status == SessionStatus.CANCELLED,
                                Period.period_number.is_(None),
                                Period.period_number <= 0,
                            )
                        )
                        .all()
                    ]
                    if date_from or date_to:
                        date_sess_q = self.db.query(ClassSession.id).filter(
                            ClassSession.timetable_entry_id.isnot(None),
                            ClassSession.status != SessionStatus.CANCELLED,
                        )
                        if date_from:
                            date_sess_q = date_sess_q.filter(ClassSession.date >= date_from)
                        if date_to:
                            date_sess_q = date_sess_q.filter(ClassSession.date <= date_to)
                        if bad_sess_ids:
                            date_sess_q = date_sess_q.filter(ClassSession.id.notin_(bad_sess_ids))
                        allowed_sess_ids = [r[0] for r in date_sess_q.all()]
                        if not allowed_sess_ids:
                            empty_counts = {
                                "total": 0, "present": 0, "pure_present": 0, "absent": 0,
                                "od": 0, "uncertain": 0, "not_entered": 0, "excluded": 0,
                            }
                            return {sid: _finalize_student(sid, dict(empty_counts), 0.0, 0.0, False) for sid in student_ids}
                        grp_q = self.db.query(
                            AttendanceRecord.student_id,
                            AttendanceRecord.status,
                            sa_func.count(AttendanceRecord.id),
                        ).filter(AttendanceRecord.session_id.in_(allowed_sess_ids))
                    else:
                        grp_q = self.db.query(
                            AttendanceRecord.student_id,
                            AttendanceRecord.status,
                            sa_func.count(AttendanceRecord.id),
                        )
                        if bad_sess_ids:
                            grp_q = grp_q.filter(AttendanceRecord.session_id.notin_(bad_sess_ids))
                    if len(student_ids) < 200:
                        grp_q = grp_q.filter(AttendanceRecord.student_id.in_(student_ids))
                    sid_set = set(student_ids)
                    status_maps: Dict[int, Dict[AttendanceStatus, int]] = {}
                    for sid, st, cnt in grp_q.group_by(AttendanceRecord.student_id, AttendanceRecord.status).all():
                        if sid not in sid_set:
                            continue
                        smap = status_maps.setdefault(sid, {})
                        smap[st] = smap.get(st, 0) + cnt
                    results: Dict[int, Dict[str, Any]] = {}
                    for sid in student_ids:
                        smap = status_maps.get(sid)
                        counts = status_counts_from_map(smap, self.policy) if smap else {
                            "total": 0, "present": 0, "pure_present": 0, "absent": 0,
                            "od": 0, "uncertain": 0, "not_entered": 0, "excluded": 0,
                        }
                        raw_pct = min(100.0, max(0.0, (counts["present"] / counts["total"]) * 100.0)) if counts["total"] > 0 else 0.0
                        pct = _safe_percentage(counts["present"], counts["total"])
                        results[sid] = _finalize_student(sid, counts, raw_pct, pct, bool(smap))
                    return results

        # General deduplicating path (handles active holidays, duplicate period slots, and IMPACT_BASED mode)
        records_query = (
            self.db.query(
                AttendanceRecord.student_id,
                AttendanceRecord.status,
                ClassSession.id,
                ClassSession.date,
                ClassSession.status,
                TimetableEntry.day_of_week,
                Period.period_number,
            )
            .join(ClassSession, AttendanceRecord.session_id == ClassSession.id)
            .join(TimetableEntry, ClassSession.timetable_entry_id == TimetableEntry.id)
            .join(Period, TimetableEntry.period_id == Period.id)
            .filter(
                AttendanceRecord.student_id.in_(student_ids),
                ClassSession.timetable_entry_id.isnot(None),
                ClassSession.status != SessionStatus.CANCELLED,
            )
        )
        if date_from:
            records_query = records_query.filter(ClassSession.date >= date_from)
        if date_to:
            records_query = records_query.filter(ClassSession.date <= date_to)
        raw_rows = records_query.all()

        if calc_mode != "IMPACT_BASED":
            # Compact tuple deduplication without allocating 100k+ SimpleNamespace objects
            best_by_sid: Dict[int, Dict[Tuple[str, int], Tuple[Tuple[int, int, int], AttendanceStatus]]] = {
                sid: {} for sid in student_ids
            }
            for sid, rec_status, sess_id, sess_date, sess_status, tt_dow, p_num in raw_rows:
                if not p_num or p_num <= 0:
                    continue
                dept = student_depts.get(sid)
                if self._is_slot_holiday_exempt(sess_date, dept, p_num):
                    continue
                actual_dow = self._date_dow_cache.get(sess_date)
                if actual_dow is None:
                    try:
                        actual_dow = datetime.strptime(sess_date, "%Y-%m-%d").strftime("%A")
                    except Exception:
                        actual_dow = ""
                    self._date_dow_cache[sess_date] = actual_dow
                day_matches = 1 if (tt_dow and tt_dow.lower() == actual_dow.lower()) else 0
                is_completed = 1 if (sess_status == SessionStatus.COMPLETED) else 0
                score = (day_matches, is_completed, sess_id)
                dmap = best_by_sid.get(sid)
                key = (sess_date, p_num)
                if dmap is not None and (key not in dmap or score > dmap[key][0]):
                    dmap[key] = (score, rec_status)

            results = {}
            for sid in student_ids:
                dmap = best_by_sid.get(sid, {})
                if dmap:
                    smap: Dict[AttendanceStatus, int] = {}
                    for _sc, st in dmap.values():
                        smap[st] = smap.get(st, 0) + 1
                    counts = status_counts_from_map(smap, self.policy)
                else:
                    counts = {
                        "total": 0, "present": 0, "pure_present": 0, "absent": 0,
                        "od": 0, "uncertain": 0, "not_entered": 0, "excluded": 0,
                    }
                raw_pct = min(100.0, max(0.0, (counts["present"] / counts["total"]) * 100.0)) if counts["total"] > 0 else 0.0
                pct = _safe_percentage(counts["present"], counts["total"])
                results[sid] = _finalize_student(sid, counts, raw_pct, pct, bool(dmap))
            return results

        student_dedup_maps: Dict[int, Dict[Tuple[str, int], Dict[str, Any]]] = {sid: {} for sid in student_ids}
        session_cache: Dict[int, Any] = {}
        raw_records = []
        for sid, rec_status, sess_id, sess_date, sess_status, tt_dow, p_num in raw_rows:
            sess_obj = session_cache.get(sess_id)
            if sess_obj is None:
                sess_obj = SimpleNamespace(
                    id=sess_id,
                    date=sess_date,
                    status=sess_status,
                    timetable_entry=SimpleNamespace(
                        day_of_week=tt_dow,
                        period=SimpleNamespace(period_number=p_num),
                    ),
                )
                session_cache[sess_id] = sess_obj
            raw_records.append(SimpleNamespace(
                student_id=sid,
                status=rec_status,
                session=sess_obj,
            ))

        for rec in raw_records:
            dedup_map = student_dedup_maps.get(rec.student_id)
            if dedup_map is not None:
                self._insert_dedup_record(dedup_map, rec, student_depts.get(rec.student_id))

        results = {}
        for sid in student_ids:
            dedup_map = student_dedup_maps.get(sid, {})
            sorted_items = sorted(
                dedup_map.values(),
                key=lambda item: (
                    item["record"].session.date,
                    item["record"].session.timetable_entry.period.period_number
                )
            )
            valid_recs = [item["record"] for item in sorted_items]
            counts = _status_counts(valid_recs, self.policy)
            cid = student_class_ids.get(sid)
            pct = _calculate_impact_based_percentage(
                valid_recs,
                self.policy,
                db=self.db,
                student_class_id=cid,
                tt_count_cache=tt_count_cache,
            )
            results[sid] = _finalize_student(sid, counts, pct, pct, len(valid_recs) > 0)

        return results

    def calculate_student_attendance(self, student_id: int) -> Dict[str, Any]:
        """
        Calculate overall attendance for a student across all sessions.
        """
        records = self._get_valid_student_attendance_records(student_id)

        counts = _status_counts(records, self.policy)

        # Selected calculation mode
        calc_mode = getattr(self.policy, "calculation_mode", "RECORD_BASED")
        if calc_mode == "IMPACT_BASED":
            pct = _calculate_impact_based_percentage(records, self.policy, db=self.db)
            raw_pct = pct
        else:
            raw_pct = min(100.0, max(0.0, (counts["present"] / counts["total"]) * 100.0)) if counts["total"] > 0 else 0.0
            pct = _safe_percentage(counts["present"], counts["total"])

        attendance_status = "NO_DATA"
        if counts["total"] > 0 or len(records) > 0:
            if raw_pct < self.policy.critical_threshold:
                attendance_status = "CRITICAL"
            elif raw_pct < self.policy.warning_threshold:
                attendance_status = "WARNING"
            else:
                attendance_status = "OK"

        # Daily half-day derivation aggregations
        records_by_date: Dict[str, List[AttendanceRecord]] = {}
        for r in records:
            d = r.session.date if r.session else None
            if d:
                if d not in records_by_date:
                    records_by_date[d] = []
                records_by_date[d].append(r)

        half_day_present = 0
        half_day_absent = 0
        full_day_present = 0
        full_day_absent = 0

        for d, d_recs in records_by_date.items():
            d_summary = derive_daily_half_day_status(d_recs, self.policy)
            res = d_summary["daily_result"]
            if res.startswith("FULL DAY PRESENT"):
                full_day_present += 1
            elif res == "FULL DAY ABSENT":
                full_day_absent += 1
            elif res.startswith("HALF DAY PRESENT") or res.startswith("HALF DAY ON-DUTY"):
                half_day_present += 1
            elif res.startswith("HALF DAY ABSENT"):
                half_day_absent += 1


        # Future recovery & missable calculations
        recovery = self.calculate_future_recovery(student_id, pct, counts)

        return {
            "student_id": student_id,
            **counts,
            "percentage": pct,
            "calculation_mode": calc_mode,
            "status": attendance_status,
            "half_day_present": half_day_present,
            "half_day_absent": half_day_absent,
            "full_day_present": full_day_present,
            "full_day_absent": full_day_absent,
            "minimum_required": self.policy.minimum_percentage,
            "warning_threshold": self.policy.warning_threshold,
            "critical_threshold": self.policy.critical_threshold,
            **recovery,
        }

    def calculate_future_recovery(
        self,
        student_id: int,
        current_pct: float,
        counts: Dict[str, int],
        avg_periods_per_day: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Calculates required future classes to reach minimum percentage (if below minimum)
        or missable future classes (if at or above minimum).
        """
        min_req = self.policy.minimum_percentage
        calc_mode = getattr(self.policy, "calculation_mode", "RECORD_BASED")
        present = counts["present"]
        total = counts["total"]

        raw_pct = (
            min(100.0, max(0.0, (present / total) * 100.0))
            if (calc_mode != "IMPACT_BASED" and total > 0)
            else current_pct
        )
        below_minimum = (raw_pct < min_req) and (total > 0)
        alert_message = "Attendance below required minimum." if below_minimum else None

        required_future_classes = 0
        estimated_working_days = 0
        missable_future_classes = 0

        if below_minimum:
            if calc_mode == "IMPACT_BASED":
                gain = getattr(self.policy, "period_present_gain", 0.25)
                if gain <= 0:
                    gain = 1.0
                diff = min_req - current_pct
                required_future_classes = math.ceil(diff / gain)
            else:  # RECORD_BASED
                # Formula: (present + x) / (total + x) >= min_req / 100
                # x * (100 - min_req) >= min_req * total - 100 * present
                if min_req >= 100.0:
                    required_future_classes = 999  # cannot reach if < 100
                else:
                    numerator = (min_req * total) - (100.0 * present)
                    denominator = 100.0 - min_req
                    if numerator <= 0:
                        required_future_classes = 0
                    else:
                        required_future_classes = math.ceil(numerator / denominator)

            # Estimate working days based on student's timetable
            if avg_periods_per_day is not None and avg_periods_per_day > 0:
                estimated_working_days = math.ceil(required_future_classes / max(1.0, avg_periods_per_day))
            else:
                student = self.db.query(Student).filter(Student.id == student_id).first()
                if student and student.class_id:
                    tt_entries = (
                        self.db.query(TimetableEntry)
                        .join(FacultyAssignment, TimetableEntry.assignment_id == FacultyAssignment.id)
                        .filter(FacultyAssignment.class_id == student.class_id)
                        .all()
                    )
                    if tt_entries:
                        unique_days = len(set(e.day_of_week for e in tt_entries))
                        total_slots = len(tt_entries)
                        avg_per_day = total_slots / max(1, unique_days)
                        estimated_working_days = math.ceil(required_future_classes / max(1.0, avg_per_day))
                    else:
                        estimated_working_days = required_future_classes
                else:
                    estimated_working_days = required_future_classes

        else:  # At or above minimum
            if total > 0:
                if calc_mode == "IMPACT_BASED":
                    loss = getattr(self.policy, "period_absent_loss", 0.25)
                    if loss <= 0:
                        loss = 1.0
                    margin = current_pct - min_req
                    missable_future_classes = math.floor(margin / loss)
                else:  # RECORD_BASED
                    # Formula: present / (total + y) >= min_req / 100
                    # y * min_req <= 100 * present - min_req * total
                    if min_req <= 0:
                        missable_future_classes = 999
                    else:
                        numerator = (100.0 * present) - (min_req * total)
                        if numerator < 0:
                            missable_future_classes = 0
                        else:
                            missable_future_classes = math.floor(numerator / min_req)

        return {
            "below_minimum": below_minimum,
            "alert_message": alert_message,
            "required_future_classes": max(0, required_future_classes),
            "estimated_working_days": max(0, estimated_working_days),
            "missable_future_classes": max(0, missable_future_classes),
        }

    def calculate_subject_attendance(self, student_id: int, subject_id: int) -> Dict[str, Any]:
        """
        Calculate attendance for a specific subject.
        """
        all_records = self._get_valid_student_attendance_records(student_id)
        records = [
            r for r in all_records
            if r.session
            and r.session.timetable_entry
            and r.session.timetable_entry.assignment
            and r.session.timetable_entry.assignment.subject_id == subject_id
        ]

        counts = _status_counts(records, self.policy)
        calc_mode = getattr(self.policy, "calculation_mode", "RECORD_BASED")
        if calc_mode == "IMPACT_BASED":
            pct = _calculate_impact_based_percentage(records, self.policy, db=self.db)
        else:
            pct = _safe_percentage(counts["present"], counts["total"])

        return {
            "student_id": student_id,
            "subject_id": subject_id,
            **counts,
            "percentage": pct,
        }

    def calculate_all_subjects_attendance(self, student_id: int) -> List[Dict[str, Any]]:
        """
        Returns subject-wise attendance breakdown for a student.
        Includes all subjects assigned to the student's class section, plus any
        subjects where the student has recorded attendance (e.g. electives, substitute sessions).
        """
        student = self.db.query(Student).filter(Student.id == student_id).first()
        if not student:
            return []

        # 1. Subjects assigned to the student's class
        assigned_subjects = []
        if student.class_id:
            assigned_subjects = (
                self.db.query(Subject)
                .join(FacultyAssignment, FacultyAssignment.subject_id == Subject.id)
                .filter(FacultyAssignment.class_id == student.class_id)
                .all()
            )

        # 2. Subjects from any attendance records the student actually has
        record_subjects = (
            self.db.query(Subject)
            .join(FacultyAssignment, FacultyAssignment.subject_id == Subject.id)
            .join(TimetableEntry, TimetableEntry.assignment_id == FacultyAssignment.id)
            .join(ClassSession, ClassSession.timetable_entry_id == TimetableEntry.id)
            .join(AttendanceRecord, AttendanceRecord.session_id == ClassSession.id)
            .filter(AttendanceRecord.student_id == student_id)
            .distinct()
            .all()
        )

        seen_subjects = set()
        results = []
        for subj in list(assigned_subjects) + list(record_subjects):
            if subj and subj.id not in seen_subjects:
                seen_subjects.add(subj.id)
                subject_data = self.calculate_subject_attendance(student_id, subj.id)
                subject_data["subject_code"] = subj.code
                subject_data["subject_name"] = subj.name
                subject_data["subject_id"] = subj.id
                results.append(subject_data)

        # Sort alphabetically by subject code for consistent presentation
        results.sort(key=lambda x: x.get("subject_code", ""))
        return results

    def calculate_period_attendance(self, student_id: int) -> List[Dict[str, Any]]:
        """
        Returns period-level attendance summary grouped by period_number across all sessions.
        """
        records = self._get_valid_student_attendance_records(student_id)

        period_map: Dict[int, Dict[str, Any]] = {}

        for rec in records:
            session = rec.session
            tt = session.timetable_entry if session else None
            period = tt.period if tt else None
            if not period:
                continue

            p_num = period.period_number
            if p_num not in period_map:
                period_map[p_num] = {
                    "period_number": p_num,
                    "period_name": period.name,
                    "records": [],
                }
            period_map[p_num]["records"].append(rec)

        results = []
        calc_mode = getattr(self.policy, "calculation_mode", "RECORD_BASED")

        for p_num in sorted(period_map.keys()):
            p_data = period_map[p_num]
            p_recs = p_data["records"]
            counts = _status_counts(p_recs, self.policy)
            if calc_mode == "IMPACT_BASED":
                pct = _calculate_impact_based_percentage(p_recs, self.policy, db=self.db)
            else:
                pct = _safe_percentage(counts["present"], counts["total"])

            results.append({
                "period_number": p_num,
                "period_name": p_data["period_name"],
                "total": counts["total"],
                "present": counts["present"],
                "pure_present": counts.get("pure_present", counts["present"]),
                "absent": counts["absent"],
                "od": counts["od"],
                "percentage": pct,
            })

        return results

    def get_date_wise_attendance(self, student_id: int) -> List[Dict[str, Any]]:
        """
        Returns date-wise attendance with period-wise breakdown.
        """
        records = self._get_valid_student_attendance_records(student_id)

        date_map: Dict[str, Dict] = {}
        for rec in records:
            session = rec.session
            date_str = session.date
            tt = session.timetable_entry
            assign = tt.assignment if tt else None
            period = tt.period if tt else None
            subj = assign.subject if assign else None

            if date_str not in date_map:
                date_map[date_str] = {"date": date_str, "periods": []}

            date_map[date_str]["periods"].append({
                "period_number": period.period_number if period else None,
                "period_name": period.name if period else None,
                "start_time": period.start_time if period else None,
                "end_time": period.end_time if period else None,
                "subject_code": subj.code if subj else None,
                "subject_name": subj.name if subj else None,
                "status": rec.status.value,
                "od_reason": rec.od_reason,
                "session_id": session.id,
            })

        result = []
        for date_str in sorted(date_map.keys()):
            entry = date_map[date_str]
            entry["periods"].sort(key=lambda p: (p["period_number"] or 0, p.get("start_time") or ""))
            
            # Derive daily half-day status using authoritative policy
            day_derived = derive_daily_half_day_status(entry["periods"], self.policy)
            entry["morning"] = day_derived["morning"]
            entry["afternoon"] = day_derived["afternoon"]
            entry["lunch"] = day_derived["lunch"]
            entry["morning_status"] = day_derived["morning"]["status"]
            entry["afternoon_status"] = day_derived["afternoon"]["status"]
            entry["daily_result"] = day_derived["daily_result"]
            entry["lunch_interval"] = "12:50 PM - 01:40 PM (Not Counted)"
            result.append(entry)

        return result

    def calculate_class_attendance_summary(
        self,
        class_id: int,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Calculate authoritative class-level attendance summary across all enrolled students.
        """
        students = (
            self.db.query(Student)
            .filter(Student.class_id == class_id, Student.is_deleted == False)
            .order_by(Student.roll_number.asc())
            .all()
        )
        if not students:
            return {
                "class_id": class_id,
                "student_count": 0,
                "overall_percentage": 0.0,
                "shortage_count": 0,
                "warning_count": 0,
                "critical_count": 0,
                "students": []
            }

        student_summaries = []
        total_present = 0
        total_eligible = 0
        shortage_count = 0
        warning_count = 0
        critical_count = 0

        min_req = self.policy.minimum_percentage
        batch_results = self.calculate_students_attendance_batch(
            [st.id for st in students],
            date_from=date_from,
            date_to=date_to,
        )

        for st in students:
            st_att = batch_results.get(st.id) or self.calculate_student_attendance(st.id)
            pct = st_att["percentage"]
            raw_pct = st_att.get("raw_percentage", pct)
            tot = st_att["total"]
            pres = st_att["present"]

            total_present += pres
            total_eligible += tot

            is_shortage = raw_pct < min_req if tot > 0 else False
            if is_shortage:
                shortage_count += 1
            if st_att["status"] == "CRITICAL":
                critical_count += 1
            elif st_att["status"] == "WARNING":
                warning_count += 1

            student_summaries.append({
                "student_id": st.id,
                "register_number": st.roll_number,
                "name": st.full_name,
                "roll_number": st.roll_number,
                "total": tot,
                "present": pres,
                "absent": st_att["absent"],
                "od": st_att["od"],
                "percentage": pct,
                "status": st_att["status"],
                "is_shortage": is_shortage,
            })

        calc_mode = getattr(self.policy, "calculation_mode", "RECORD_BASED")
        if calc_mode == "IMPACT_BASED" and student_summaries:
            overall_pct = round(sum(s["percentage"] for s in student_summaries) / len(student_summaries), 2)
        else:
            overall_pct = _safe_percentage(total_present, total_eligible)

        return {
            "class_id": class_id,
            "student_count": len(students),
            "total_eligible_units": total_eligible,
            "total_credited_units": total_present,
            "overall_percentage": overall_pct,
            "shortage_count": shortage_count,
            "warning_count": warning_count,
            "critical_count": critical_count,
            "minimum_percentage": min_req,
            "students": student_summaries
        }

    def calculate_department_attendance_summary(
        self,
        department: str,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Calculate authoritative department-level attendance summary across all classes.
        """
        classes_q = self.db.query(ClassSection)
        if department:
            classes_q = (
                classes_q
                .join(Student, Student.class_id == ClassSection.id)
                .filter(Student.department == department, Student.is_deleted == False)
                .distinct()
            )
        classes = classes_q.order_by(ClassSection.name.asc()).all()

        class_summaries = []
        dept_total_present = 0
        dept_total_eligible = 0
        dept_student_count = 0
        dept_shortage_count = 0

        for cs in classes:
            c_sum = self.calculate_class_attendance_summary(cs.id, date_from, date_to)
            class_summaries.append({
                "class_id": cs.id,
                "class_name": cs.name,
                "student_count": c_sum["student_count"],
                "overall_percentage": c_sum["overall_percentage"],
                "shortage_count": c_sum["shortage_count"],
            })
            dept_total_present += c_sum.get("total_credited_units", 0)
            dept_total_eligible += c_sum.get("total_eligible_units", 0)
            dept_student_count += c_sum["student_count"]
            dept_shortage_count += c_sum["shortage_count"]

        calc_mode = getattr(self.policy, "calculation_mode", "RECORD_BASED")
        if calc_mode == "IMPACT_BASED" and class_summaries:
            dept_pct = round(sum(c["overall_percentage"] for c in class_summaries) / len(class_summaries), 2)
        else:
            dept_pct = _safe_percentage(dept_total_present, dept_total_eligible)

        return {
            "department": department,
            "student_count": dept_student_count,
            "total_eligible_units": dept_total_eligible,
            "total_credited_units": dept_total_present,
            "overall_percentage": dept_pct,
            "shortage_count": dept_shortage_count,
            "classes": class_summaries
        }

    @staticmethod
    def resolve_student_year_of_study(class_section, student=None) -> str:
        """
        Authoritatively resolves the student's Year of Study (e.g. 'Year 1', 'Year 2', 'Year 3', 'Year 4').
        If the year cannot be determined, returns 'Year not available'.
        """
        if not class_section:
            if student and getattr(student, "semester", None):
                try:
                    s_int = int(student.semester)
                    y_num = (s_int + 1) // 2
                    if 1 <= y_num <= 4:
                        return f"Year {y_num}"
                except Exception:
                    pass
            return "Year not available"
        
        gl = getattr(class_section, "grade_level", None)
        if gl and gl != "None" and str(gl).strip():
            gl_clean = str(gl).strip().lower()
            if "iv" in gl_clean or "4" in gl_clean:
                return "Year 4"
            elif "iii" in gl_clean or "3" in gl_clean:
                return "Year 3"
            elif "ii" in gl_clean or "2" in gl_clean:
                return "Year 2"
            elif "i" in gl_clean or "1" in gl_clean:
                return "Year 1"
        
        c_name = getattr(class_section, "name", "")
        if c_name:
            c_lower = c_name.lower()
            if "iv year" in c_lower or "year 4" in c_lower or "4th year" in c_lower:
                return "Year 4"
            elif "iii year" in c_lower or "year 3" in c_lower or "3rd year" in c_lower:
                return "Year 3"
            elif "ii year" in c_lower or "year 2" in c_lower or "2nd year" in c_lower:
                return "Year 2"
            elif "i year" in c_lower or "year 1" in c_lower or "1st year" in c_lower:
                return "Year 1"
                
        return "Year not available"

    def get_student_shortage_list(
        self,
        class_id: Optional[int] = None,
        department: Optional[str] = None,
        threshold: Optional[float] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Retrieves all students with attendance percentage strictly below the minimum threshold.
        """
        thresh = threshold if threshold is not None else self.policy.minimum_percentage
        query = (
            self.db.query(Student)
            .options(joinedload(Student.class_section))
            .filter(Student.is_deleted == False)
        )
        if class_id is not None:
            query = query.filter(Student.class_id == class_id)
        if department is not None:
            query = query.filter(Student.department == department)

        students = query.order_by(Student.roll_number.asc()).all()
        shortage_items = []
        if not students:
            return []

        batch_results = self.calculate_students_attendance_batch(
            [st.id for st in students],
            date_from=date_from,
            date_to=date_to,
        )

        for st in students:
            st_att = batch_results.get(st.id) or self.calculate_student_attendance(st.id)
            raw_pct = st_att.get("raw_percentage", st_att["percentage"])
            if st_att["total"] > 0 and raw_pct < thresh:
                cs = st.class_section
                yos = self.resolve_student_year_of_study(cs, st)
                shortage_items.append({
                    "student_id": st.id,
                    "student_name": st.full_name,
                    "register_number": st.roll_number,
                    "class_id": st.class_id,
                    "class_name": cs.name if cs else "—",
                    "year_of_study": yos,
                    "department": st.department,
                    "present_periods": st_att["present"],
                    "total_periods": st_att["total"],
                    "percentage": st_att["percentage"],
                    "status": st_att["status"],
                    "shortage_margin": round(thresh - raw_pct, 2),
                    "required_future_classes": st_att.get("required_future_classes", 0),
                    "estimated_working_days": st_att.get("estimated_working_days", 0),
                })

        shortage_items.sort(key=lambda x: x["percentage"])
        return shortage_items
