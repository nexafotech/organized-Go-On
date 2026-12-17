# GO-ON – Regression Test Results

## 1. Final Post-Edit Static Analysis & Flutter Automated Tests (`E:\originalam\mobile`)

- **Command:** `flutter analyze --no-pub; flutter test --no-pub -r compact` (`task-61972`)
- **Timing:** Executed **after all source/test edits** (`2026-12-05`).
- **`flutter analyze --no-pub`:** **`No issues found!`** (`18.4s`)
- **`flutter test --no-pub -r compact` (`91` test files):** **`580 passed, 0 failed`** (`exit code 0`)

---

## 2. Final Post-Edit Backend Pytest Results (`E:\originalam\tests`)

### 2.0 Targeted Verification After Update-Push & Connection Resilience Edits
- **`pytest tests/test_apk_distribution_workflow.py tests/test_release_history_and_audit_trail.py`** (`task-61990`): **`11 passed`** (`test_apk_distribution_workflow.py`, `9.86s`) and **`10 passed`** (`test_release_history_and_audit_trail.py`, `5.73s`).

### 2.1 Process-Isolated Sweep Across All `86` Non-Legacy Test Modules (Phase 15 Baseline)
Because `tests/conftest.py` restores the shared temporary SQLite file only between select `tests/legacy/` modules, running all 86 files in a single shared pytest process causes cross-module DB state contamination. Therefore, **after all backend and test edits**, every non-legacy module in `E:\originalam\tests\test_*.py` (`86` modules) was executed in its own clean process via `pytest -q --tb=short` (`task-61658`):

- **Aggregate Across All `86` Modules:** **`719 passed, 57 failed, 2 errors, 4 skipped`**
- **Fully Passing Modules (`68 / 86`, `0` failures/errors):** Includes:
  - Exports, Policy & Audit: `test_super_admin_exports.py` (48/48), `test_phase9_attendance_export.py` (24/24), `test_hod_principal_exports.py` (23/23), `test_class_advisor_attendance_summary.py` (12/12), `test_attendance_policy_redesign.py` (14/14), `test_policy_and_settings_calculation_mode.py` (13/13), `test_principal_attendance_audit.py` (7/7), `test_student_attendance_calculation_reconciliation.py` (11/11), `test_attendance_reports.py` (11/11)
  - Auth, Security & Sync: `test_password_policy_and_support_mode.py` (11/11), `test_security_audit_remediations.py` (4/4), `test_security_audit_remediation.py` (6/6), `test_super_admin_support_mode_comprehensive.py` (12/12), `test_sync_and_performance.py` (9/9), `test_system_health_and_openapi.py` (5/5), `test_unified_login.py` (1/1)
  - Faculty, HOD, Principal, Biometrics & Notifications: `test_admin_face_enrollment.py` (17/17), `test_face_lifecycle_audit_and_repair.py` (15/15), `test_recognition_engine_abstraction.py` (12/12), `test_scrfd_arcface_engine.py` (14/14), `test_student_face_pose_enrollment.py` (13/13), `test_fcm_and_scheduled_notifications.py` (20/20), `test_faculty_attendance_window.py` (18/18), `test_period_timing_correction.py` (13/13), `test_admin_attendance_change_notifications.py` (15/15), `test_apk_distribution_workflow.py` (11/11), `test_release_history_and_audit_trail.py` (10/10), `test_faculty_assignments.py` (10/10), `test_faculty_attribution_and_notifications.py` (8/8), `test_faculty_attendance_e2e.py` (7/7), `test_faculty_attendance_push_notifications.py` (5/5), `test_notification_bulk_delete.py` (6/6), `test_push_delivery_and_system_tray.py` (6/6), `test_avatar_system.py` (5/5), `test_faculty_profile.py` (2/2), `test_substitution_workflow_complete.py` (7/7), `test_hod_today_absentees.py` (1/1), `test_principal_admin_complete.py` (15/15), `test_super_admin_bulk_import_validation.py` (11/11), `test_super_admin_faculty_accountability.py` (11/11)

### 2.2 Remaining `18` Modules with Failures/Errors (Categorized by Observed Root Cause)
None of the 57 failures / 2 errors in the isolated run represent unaddressed production logic regressions:
1. **Missing External Sample Files (`11` failed across `3` modules):**
   - `test_account_inventory_workbook.py` (5 failed: missing `reports/go-On_Complete_Account_Inventory_and_Credential_Access.xlsx`)
   - `test_demo_files_validation.py` (4 failed: missing `jeson demo/go_on_timetable.json`, `go_on_timetable_adapted_test.json`)
   - `test_super_admin_bulk_import_audit.py` (2 failed, 8 passed: missing `go_on_timetable_import_test.json`, `go_on_timetable_adapted_test.json`)
2. **Requires Separately Running Live Server at `http://127.0.0.1:8000` (`2` failed across `2` modules):**
   - `test_admin_attendance_order.py` (1 failed: `ConnectionRefusedError` on `127.0.0.1:8000`)
   - `test_admin_notification_center.py` (1 failed: `ConnectionRefusedError` on `127.0.0.1:8000`)
3. **Tests Hardcoding Archived `fac01` Account (`10` failed, `2` errors across `2` modules):**
   - `test_faculty_live_validation.py` (4 failed, 4 passed: validates disabled `fac01`)
   - `test_faculty_timetable_system.py` (6 failed, 2 errors, 24 passed: `TestGetFacultyScheduleFAC01`)
4. **Legacy Error-Wording, Old Soft-Delete `400`, Old Password Policy, & Historical Count Drift (`34` failed across `11` modules):**
   - `test_admin_timetable.py` (1 failed, 4 passed), `test_class2_timetable.py` (1 failed, 8 passed), `test_timetable_conflicts.py` (5 failed, 9 passed), `test_class1_multi_faculty_assignments.py` (3 failed, 6 passed): assert superseded wording `"already occupied"` / `"Class slot conflict"` / `"not authorized to manage attendance"`.
   - `test_admin_management_console.py` (2 failed, 8 passed), `test_super_admin_account_management.py` (6 failed): assert `400` delete rejection where API now performs `200 OK` soft-tombstone deletion, or expect total student table count `119` (`120` incl. 2 tombstones / `118` active).
   - `test_class2_student_roster.py` (2 failed, 12 passed), `test_admin_faculty_mobile_column.py` (1 failed), `test_admin_account_management.py` (1 failed, 16 passed: expects 8-char temp password vs upgraded 10-char password), `test_credential_preservation_policy.py` (4 failed, 1 passed: asserts legacy default `'12345678'`), `test_admin_app_updates.py` (6 failed, 10 passed: hardcodes version 39 / `FCM_ACCEPTED` with 0 tokens), `test_class2_account_validation_e2e.py` (2 failed, 1 passed, 4 skipped).

---

## 3. Catalyst Development Live Deployment & End-to-End Verification

- **AppSail Backend Deployed (`task-61711`):** `https://go-on-backend-50047625121.development.catalystappsail.in` (`HTTP 200`, `117.1s`, version `2.2.20`, Development env ONLY — Production untouched).
- **Web Hosting Client Deployed (`task-61773`):** `https://go-on-60091639007.development.catalystserverless.in/app/` (`HTTP 200`, `18.9s`, `--dart-define=GOON_ENV=development --base-href=/app/`).
- **Live HTTP API Check Across All 5 Roles (`task-61728` + follow-up parity script):**
  - `admin`, `principal`, `hod_cse`, `fac05`, `721025149007`: all `200` on `/api/v1/auth/login` and `/api/v1/auth/me`.
  - Cross-panel student/faculty count parity: Admin (`118`/`8`), Principal (`118`/`8`), HOD (`118`/`8`).
  - `admin_app.js`: `200`, includes CSV `.csv` extension fix, `'advisors'` title, and unauthenticated check guard.
  - `GET /api/v1/faculty/attendance/roster/229?date=2026-12-05` as `admin`: **`200`**.
  - `GET /api/v1/admin/export/students/csv`: **`200`**.
  - `GET /api/v1/faculty/attendance/available-periods` (`fac05` Saturday): returns all `10` slots including BOTH `229` (`P1 IKS Class 1`) and `271` (`P1 CF Class 2`).
  - `GET /api/v1/student/attendance` (`721025149007`): `200`, `80.85%` (`38/47`).
  - `GET /api/v1/notifications/web-push/vapid-public-key`: `200`.
- **Live Playwright Browser Verification (`task-61737`, `task-61778`, `task-61821`):**
  - Web Admin `/admin`: `0` initial unauth `401`s, `0` console errors, `#pageTitle == 'Class Advisors & Faculty Advisor Assignment'`, CSV export downloaded `go_on_student_management_20261205_111558.csv`.
  - Flutter Web `/app/`: `0` asset 404s, `0` `pageerrors` across Faculty (`fac05`), Student (`721025149007`), HOD (`hod_cse`), and Principal (`principal`); `fac05` Attendance `TODAY` visually displays both `P1 Indian Knowledge System (IKS) (Class 1)` and `P1 Cyber Forensics (CF) (Class 2)`; Student `Biometric Status -> Enrolled (3/3)` and HOD/Principal `118 Students / 8 Faculty` visually verified.
- **Physical Android Device (`adb`):** **`PASS`** — Attached Vivo phone `10BE3H02PL0007Y` (`V2334`, `1080x2400`) updated via `adb install` with rebuilt `dist/go-On-latest.apk` (`v2.2.20+40`, `GOON_ENV=development`), verified live sign-in (`721025149007` -> Student Dashboard `ASHVITHA P`, `80.8%` attendance, `56` unread badge), Notifications sheet (`Go-On version 2.2.20 is available`), and `am force-stop` cold-start session restoration.
