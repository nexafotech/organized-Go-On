# GO-ON – Attendance Logic Audit

**Status:** Phase Five Complete (Math, Boundaries, Session Lifecycle & Live Reconciliation Verified — Fixes Pending in Phase Fifteen)

---

## 1. Formula & Policy Matrix Verification (`app/engines/policy_engine.py`)
1. **`RECORD_BASED` vs `IMPACT_BASED`**: Verified via isolated pytest runs (`test_policy_and_settings_calculation_mode.py`, `test_attendance_policy_redesign.py`) — math formulas compute cleanly for active students, EXCEPT explicit `calculation_mode: null` bypasses validation (`BUG-012`).
2. **`OD` Calculation Modes (`_status_counts`, `L76-139`)**:
   - `COUNT_AS_PRESENT`: `total += 1`, `present += 1`, `pure_present = present - od`.
   - `EXCLUDE_FROM_DENOMINATOR`: `excluded += 1` (neither numerator nor denominator).
   - `COUNT_SEPARATELY`: `total += 1`, `od += 1`, `present` unchanged.
   - **Defect Confirmed (`BUG-013`)**: `principal.py:734, 755` (`/principal/attendance` monitoring) sums `present + absent` instead of Policy numerator/denominator when `od_calculation_mode == COUNT_SEPARATELY`; `principal_export_service.py:726, 887, 1043` & `hod_export_service.py:160` hardcode `OD` into `PRESENT`.
3. **Percentage Precision & Threshold Boundary (`BUG-011`)**:
   - `_safe_percentage` (`policy_engine.py:155`) returns `round(..., 1)`.
   - Shortage checks (`below_minimum` `L722`, `get_student_shortage_list` `L1015`, `get_classes_with_shortage` `L1175`, `hod_advanced_reports_service.py:1991`) compare **after** rounding to 1 decimal, causing `74.95% – 74.999%` to round to `75.0%` and escape `Shortage (<75%)`.
   - Also breaks `2`-decimal expectations in `test_class_advisor_attendance_summary` (`66.1` vs `66.15`, `33.3` vs `33.33`) and diverges from `attendance_report_service.py:261-272` (`round(..., 2)`).
4. **Ignored Parameters in `policy_engine.py`**:
   - `get_student_shortage_list(..., date_from, date_to)` (`L1004`) drops `date_from`/`date_to` when calling `calculate_students_attendance_batch`.
   - `calculate_department_attendance_summary(department, ...)` (`L1065`) queries all `ClassSection` rows without filtering `department`.

---

## 2. Live Catalyst Dev Cross-Portal Mathematical Reconciliation (`2026-12-05`)
- **Student Portal (`721025149001` / `721025149007`)**:
  - `721025149001`: `38 / 48 = 79.2%` across Overall, Period Summary sum, and Subject Summary sum (`100%` self-consistent).
  - `721025149007` (live UI screenshot `student_01_dashboard.png`): `38 / 47 = 80.9%`, `9 / 47 = 19.1%` Absent, `0 / 47` OD, `47 Total`.
- **HOD & Principal Shortage Lists**:
  - Live HOD `/attendance/shortage-list` and Principal `/attendance` both return exactly `1` student: `ABISHEK A (721025149002)` at `34 / 47 = 72.3%` (`< 75%`).
- **Admin vs Principal Divergence (`BUG-013`, `BUG-010`)**:
  - Admin `/dashboard-stats`: `118` students, `81.0%` overall attendance.
  - Principal `/departments`: `118` students, `80.8%` attendance rate (`principal.py:335-340` omits `ClassSession.status != SessionStatus.CANCELLED` and session/student deduplication).
  - Admin Flutter/Web Biometrics & Advisors: shows `120` students (`35` enrolled / `85` pending; `65 + 55`) due to missing `Student.is_deleted == False` (`BUG-010`).

---

## 3. Session Lifecycle, Today's Absentees & Pending vs Submitted Rule
- **HOD `Today's Absentees` (`build_hod_today_absentees_status_report`, `hod_advanced_reports_service.py:2504+`)**:
  - Verified live on `hod_shortage.png` (`2026-12-05` Saturday): correctly reports `0 Completed | 14 Pending | 0 Absent Students` and displays `"Faculty needs to update today's attendance."` with exact 14 pending slots instead of marking unsubmitted students as Absent.
  - Also exposes DB double-booking (`BUG-007`): `Santhiya` listed simultaneously in `Class 1` and `Class 2` at `Period 1 (09:10 - 10:00)`.
- **Global `CANCELLED` & Soft-Delete Gaps (`BUG-008`, `BUG-010`)**:
  - `attendance_engine.py:2216-2225` (`get_class_daily_summary`), `faculty.py:697, 927-934, 1085, 1111, 1354`, `principal.py:151, 158, 270`, `hod_export_service.py`, `principal_export_service.py`, and `attendance_report_service.py:298, 315` omit `ClassSession.status != SessionStatus.CANCELLED` and/or `Student.is_deleted == False`.
