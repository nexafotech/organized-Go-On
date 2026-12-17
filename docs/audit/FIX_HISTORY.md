# GO-ON – Fix History

**Updated:** 2026-12-05 (All Phase Fifteen Repairs Applied & Verified Locally and on Catalyst Development)

---

## 1. Flutter Web & Biometrics (`BUG-015`, `BUG-017`, `BUG-019`)
- **`E:\originalam\mobile\lib\services\biometric_enrollment_service.dart`**: Fixed `_isValidating` -> `_isLoading`, added required `fileField: 'file'` on `validatePoseBytes` and `captureTemplateBytes`, matched `ApiException` state, and removed unused `dart:typed_data` import.
- **`E:\originalam\mobile\lib\student\screens\biometric_enrollment_screen.dart`**: Refactored `_takeLivePhoto`, `_pickAndValidateImage`, `_submitCapture`, reset handler, `Image.memory` preview, mirror toggle, and visibility guards to use `Uint8List` (`_selectedImageBytes`/`_selectedImageName`) + `validatePoseBytes`/`captureTemplateBytes` without `dart:io.File`.
- **`E:\originalam\mobile\lib\admin\screens\admin_student_face_screen.dart:3289`**: Replaced Windows filesystem path hint with neutral `r'e.g. /data/student_faces'`.
- **`mobile/test/` (`11` files)**: Reconciled outdated UI copy/version expectations (`app_version_sync_test.dart`, `app_update_banner_auto_dismiss_test.dart`, `biometric_enrollment_test.dart`, `face_movement_animation_test.dart`, `class_advisor_sunday_no_class_test.dart`, `daily_attendance_summary_dialog_test.dart`, `export_real_downloads_test.dart`, `profile_update_card_test.dart`, `student_attendance_legend_test.dart`, `faculty_dashboard_debug_test.dart`, `faculty_dashboard_redesign_spec_test.dart`, `faculty_real_data_test.dart`, `timetable_ux_test.dart`).
- **Verification**: `flutter analyze --no-pub` -> `No issues found!`; `flutter test --no-pub -r compact` -> `+580: All tests passed!`. Live Flutter Web verified via Chrome Playwright (`FAC05`, `Student`, `HOD`, `Principal` all `pageerrors=[]`).

## 2. Web Admin Console (`BUG-002`, `BUG-003`, `BUG-017`)
- **`E:\originalam\app\static\js\admin_app.js`**:
  - `L805`: Added `'advisors': 'Class Advisors & Faculty Advisor Assignment'` to `titleMap`.
  - `L1083`: Guarded `checkAdminAuth()` with `if (!getAuthToken()) { showAdminLoginModal(""); return false; }`.
  - `L16517-16518`: Fixed `exportAdminPage` so `'csv'` sets both `fmt = 'csv'` and `ext = 'csv'` instead of `'pdf'`.
- **Verification**: Live Playwright on `https://go-on-backend-50047625121.development.catalystappsail.in/admin` confirmed `0` initial `401`s, `0` console errors, `#pageTitle == 'Class Advisors & Faculty Advisor Assignment'`, and CSV export download `go_on_student_management_20261205_111558.csv`.

## 3. Auth Token Rotation & Microsecond `iat_ts` (`BUG-014`)
- **`E:\originalam\app\core\security.py:22-37`**: Added `issued_at: Optional[datetime] = None` parameter to `create_access_token` with microsecond precision `"iat_ts"`.
- **`E:\originalam\app\api\auth.py:681-740`**: Updated `change_password` to set `password_changed_at = now_utc`, mint a rotated JWT (`issued_at = now_utc + timedelta(microseconds=1)`), save `session_token = new_access_token`, update auth cookies (`COOKIE_NAME`, `am_token`), and return `access_token`.
- **`E:\originalam\mobile\lib\services\auth_service.dart:469-480`**: Saved rotated `response['access_token']` via `_secureStorage.saveAccessToken(...)` prior to calling `/api/v1/auth/me`.
- **Verification**: `tests/test_password_policy_and_support_mode.py` (`11 passed` in isolation).

## 4. Security, Recognition Factory & Policy Calculation Precision (`BUG-004`, `BUG-011`, `BUG-012`, `BUG-016`, `BUG-018`)
- **`E:\originalam\app\core\config.py:50-56`**: Restored `RuntimeError("FATAL CONFIGURATION ERROR...")` in `validate_production_configuration()` when `ENVIRONMENT in ("production", "prod")` uses `_DEFAULT_DEV_SECRET`.
- **`E:\originalam\app\engines\recognition\factory.py:174-178`**: Raised `ValueError` instead of silent fallback for unsupported explicit engine names.
- **`E:\originalam\app\engines\policy_engine.py` & `E:\originalam\app\services\hod_advanced_reports_service.py`**:
  - `_safe_percentage` (`policy_engine.py:155`) changed to `round(..., 2)`.
  - Shortage comparisons evaluate `< threshold` against unrounded `raw_percentage` (`policy_engine.py` batch, single student, recovery, class summary, shortage list, and `hod_advanced_reports_service.py:1989`).
  - `calculate_class_attendance_summary` propagates `date_from`/`date_to`; `calculate_department_attendance_summary` scopes classes to active non-deleted students in that department; `get_student_shortage_list` accepts `date_from`/`date_to`.
- **`E:\originalam\app\api\faculty.py:162, 184` & `E:\originalam\app\engines\attendance_engine.py:1113, 1169, 1266, 1325`**: Added `is_admin: bool = False` override so `ADMIN` can access `/faculty/attendance/roster/{id}` and `/faculty/attendance/submit`.
- **Verification**: `test_security_audit_remediations.py` (4/4), `test_recognition_engine_abstraction.py` (12/12), `test_class_advisor_attendance_summary.py` (12/12), `test_attendance_policy_redesign.py` (14/14), `test_policy_and_settings_calculation_mode.py` (13/13), plus live Dev `GET /api/v1/faculty/attendance/roster/229?date=2026-12-05 -> HTTP 200` as `admin`.

## 5. Soft-Delete (`is_deleted == False`), `CANCELLED` Exclusion, OD & Notification Consistency (`BUG-006`, `BUG-008`, `BUG-010`, `BUG-013`)
- **`E:\originalam\app\models\academic.py:72-95`**: Filtered out deleted faculty in `is_faculty_authorized` and `all_authorized_faculty`.
- **`app/api/admin.py`, `admin_enrollment.py`, `principal.py`, `faculty.py`, `faculty_recognition.py`, `hod.py`**, **`app/engines/attendance_engine.py`**, **`app/services/attendance_report_service.py`**, **`hod_export_service.py`**, **`principal_export_service.py`**, **`admin_export_service.py`**: Applied `is_deleted == False` and `SessionStatus.CANCELLED` exclusions consistently, unified `OD` mode calculations across Principal/HOD/Exports, and scoped `admin_export_service` biometrics to active recognition model.
- **`E:\originalam\app\services\notification_service.py`**: Added `is_deleted == False` recipient guards and restored `"faculty_id"` in `send_attendance_marking_notifications` `data_payload` (`L984`).
- **Verification**: `test_hod_principal_exports.py` (23/23), `test_super_admin_exports.py` (48/48), `test_phase9_attendance_export.py` (24/24), `test_principal_attendance_audit.py` (7/7), `test_faculty_attribution_and_notifications.py` (8/8), `test_faculty_attendance_push_notifications.py` (5/5), and live Dev `118` students / `8` faculty parity across Admin, Principal, and HOD.

## 6. APK Local-First Resolution & Catalyst Development Deployment Tooling (`BUG-001`, `BUG-005`)
- **`E:\originalam\app\services\app_update_service.py:674-748`**: Prioritized local `data/apk_releases/` candidates in `find_release_file` before remote HTTP URL fallback.
- **`E:\originalam\scripts\deploy_appsail_python.py`**: Replaced stalled Windows SChannel `curl.exe` upload with IPv4-forced retryable `requests.Session().put(...)` (`117.1s` HTTP `200`).
- **Flutter Web Catalyst Build**: Built with `--dart-define=GOON_ENV=development --base-href=/app/` and synced to `client/` (preserving `404.html` and `goon-webpush*.js`), deployed to Catalyst Development Web Hosting (`18.9s` HTTP `200`).

## 7. SQLite Data Integrity Repair & Test Fixture Isolation (`BUG-009`, `BUG-019`)
- **`attendance_system.db`** (backup at `backups/attendance_system_pre_audit_fix_20261205.db`): Repaired all `250` orphaned FKs (`PRAGMA foreign_key_check == []`), purged `111` stuck `ACTIVE`, `5` empty `COMPLETED`, duplicate sessions, `te.id=278` Class 4 Wed P4 overlap, `6` residual test users (`141, 222, 1473, 1474, 1510, 1511`), stale `'REVOKED'` token on `principal`, renamed `'Showmiya (Sync Verified)'` -> `'Showmiya'`, and disabled archived `fac01`.
- **Reconciled Backend Test Fixtures (`12` files)**: Fixed stale assertions/mock inputs in `tests/test_admin_face_enrollment.py`, `test_recognition_engine_abstraction.py`, `test_face_lifecycle_audit_and_repair.py`, `test_faculty_attribution_and_notifications.py`, `test_release_history_and_audit_trail.py`, `test_policy_and_settings_calculation_mode.py`, `test_principal_attendance_audit.py`, `test_password_policy_and_support_mode.py`, `test_attendance_policy_redesign.py`, `test_avatar_system.py`, `test_faculty_profile.py`, `test_faculty_attendance_push_notifications.py`, `test_faculty_attendance_window.py`, `test_period_timing_correction.py`, and `test_system_health_and_openapi.py`.

## 8. Admin Panel Version Push (`v2.2.20+40`) & Connection Resilience Hardening
- **Admin Update Push (`app/services/app_update_service.py`, `app/api/admin_app_updates.py`, `app/static/js/admin_app.js`)**:
  - Filtered `_record_inapp_release_notifications` and `_dispatch_web_push_release` with `User.is_deleted == False`, returned `inapp_sent` and `web_push_sent` counts from `dispatch_release_notifications` and `retry_notifications`, and added **"Push Update to All Users"** in the Active Release card (`admin_app.js:16089`) and per-row bell trigger (`admin_app.js:16137`).
  - Published `AppRelease #32` (`v2.2.20`, Build `+40`, `76,461,744` bytes) to Catalyst Development and pushed live (`inapp_sent: 128`).
- **Connection & Cold-Start Resilience (`main.py`, `mobile/lib/core/network/api_client.dart`, `server_connectivity.dart`, `mobile/lib/services/auth_service.dart`, `mobile/lib/auth/screens/login_screen.dart`)**:
  - Raised `main.py:224-228` startup wait `8s -> 25s`; added `_recycleDefaultHttpClient()` on transport/TLS/timeout errors, gateway `BAD_REQUEST` proxy `503` mapping, and `[500ms, 1200ms, 2500ms, 4000ms]` backoff in `api_client.dart`; raised auth login timeout (`25s`), `/auth/me` (`20s`), and `server_connectivity.dart` (`8s`, catching `TlsException`); added inline **Retry** button on `login_screen.dart` error banner.
- **Verification**: `flutter analyze --no-pub` (`No issues found!`), `flutter test --no-pub -r compact` (`580 passed, 0 failed`), `pytest tests/test_apk_distribution_workflow.py tests/test_release_history_and_audit_trail.py` (`11 passed` / `10 passed`), and live `adb` verification on physical Vivo device `10BE3H02PL0007Y` (`V2334`) confirming login, dashboard (`ASHVITHA P`, `80.8%`), `v2.2.20` notification tray, and cold-start session restoration.
