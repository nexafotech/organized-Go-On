# GO-ON – Business Logic Audit

**Status:** Phase Two–Fourteen Audit Complete (Confirmed Defects Mapped to Repairs)

---

## Summary of Verified Logic Findings
1. **Attendance & Policy Engine (`app/engines/policy_engine.py`, `app/api/admin_settings.py`, `app/api/principal.py`)**:
   - `BUG-011`: `_safe_percentage` (`L155`) rounds to 1 decimal before shortage comparisons (`74.95%–74.999%` treated as `>= 75%`); `get_student_shortage_list` ignores `date_from`/`date_to`; `calculate_department_attendance_summary` ignores `department`.
   - `BUG-012`: `admin_settings.py:297` allows explicit `calculation_mode: null` (`200` instead of `400`).
   - `BUG-013`: `/principal/departments` (`80.8%`) diverges from `/admin/dashboard-stats` (`81.0%`), `/principal/attendance` ignores `od` under `COUNT_SEPARATELY`, and Principal/HOD attendance exports omit `SessionStatus.CANCELLED` and `od_calculation_mode`.
2. **Attendance Session Lifecycle & Attribution (`attendance_engine.py`, `faculty.py`, `faculty_recognition.py`)**:
   - **Live Photo Recognition Verified**: Local `TestClient` + live Catalyst Dev `/api/v1/faculty/attendance/batch-recognize` recognize `721025149003` (`AKASH K`: `95.32%` live / `100%` local) and `721025149047` (`RITHANYA SHREE V`: `87.74%`). Invalid/corrupted placeholder files (`721025149001\face.jpg`) are cleanly rejected as `ERROR: Invalid or unreadable image file format.` (`photos_processed=0`).
   - All `35` enrolled `w600k_r50` student faces belong to `Class 4` (`II Year CSE Cyber Security - Class 1`), while `Class 5` (`Class 2`) has `0` enrolled `w600k_r50` templates.
   - `BUG-007`: Double-booked P1 slot causes Flutter `faculty_attendance_screen.dart:86, 642` `GlobalKey` collision (`periodNumber`), hiding `Class 1` (`229`) from Faculty `TODAY` attendance cards!
   - `BUG-018`: `ADMIN` gets `403` on `/faculty/attendance/roster/{id}` despite having access on `/batch-recognize` and `/reports/*`.
3. **Notification & Web Push Architecture (`notification_service.py`, `fcm_service.py`, `web_push_service.py`, `goon-webpush*.js`, Flutter)**:
   - `BUG-006`: `fcm_service.py:2576` omits `"success": True` for Web Push, causing `NotificationLog.status = FAILED` on web-only deliveries; `check_and_send_next_class_reminders` dispatches duplicate Web Pushes (`L722, L837`); `web_push_service.py:61-62` hardcodes root-relative icon paths `/icons/...` instead of `/app/`-safe paths; `goon-webpush-sw.js:170` lacks auth token on `pushsubscriptionchange`; Flutter `_pollNotifications` misses updated/reused attendance notification IDs and suppresses in-app popup fallback on Web when browser permission != `'granted'`.
   - `BUG-010`: Multiple recipient queries omit `is_deleted == False`.
4. **Authentication & Security (`security.py`, `deps.py`, `auth.py`, `config.py`, `auth_service.dart`)**:
   - `BUG-004`: `config.py:56` fails open in production when `SECRET_KEY` is missing (`test_production_secret_key_safeguard` fails).
   - `BUG-014`: Integer-second `iat` race rejects tokens minted in the same second as `password_changed_at`; `/change-password` sets `session_token = "REVOKED"`, causing immediate `/auth/me` `401` in `AuthService.changePassword`.
5. **Biometrics, App Updates & Flutter Web Compatibility**:
   - `BUG-015`: Student Web biometric enrollment (`biometric_enrollment_service.dart`, `biometric_enrollment_screen.dart`) crashes on Web `dart:io.File`.
   - `BUG-016`: `RecognitionEngineFactory.get_engine` silently falls back instead of raising `ValueError` on unknown engine names.
   - `BUG-001`: Active `AppRelease #31` redirects to missing Catalyst Serverless APK URL (`404`); `admin_app.js:16083, 16111` has wrong fallback route `/api/v1/updates/...`.
