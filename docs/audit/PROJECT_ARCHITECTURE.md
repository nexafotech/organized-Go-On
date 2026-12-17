# GO-ON – Project Architecture

**Audit Date:** 2026-12-05
**Repository:** `E:\originalam`
**Application Version:** `2.2.20` (`version_code: 40`)
**Platform Scope:** FastAPI Python Backend + Embedded Super Admin Web Console (`Jinja2` / `admin_app.js`) + Flutter Web / Android / iOS Client + Zoho Catalyst AppSail & Web Hosting

---

## 1. High-Level System Architecture

```
+-------------------------------------------------------------------------+
|                           Client Surfaces                               |
|                                                                         |
|  1. Flutter Web SPA (client/ hosted on Catalyst Web Hosting /app/)      |
|     - Unified Login -> Student, Faculty/Advisor, HOD, Principal, Admin  |
|     - Web Push via W3C VAPID + Service Worker (goon-webpush.js / sw.js) |
|     - Real-time Sync polling GET /api/v1/sync/status (2s heartbeat)     |
|                                                                         |
|  2. Flutter Mobile (mobile/lib/, Android APK + iOS IPA pipeline)        |
|     - Camera + File Picker, Local Notifications + FCM                   |
|                                                                         |
|  3. Super Admin Web Console (app/templates/admin_panel.html +           |
|     app/static/js/admin_app.js served at /admin/)                       |
|     - Full 19-tab Admin Portal + SSE /api/v1/sync/stream (3s fallback)  |
+------------------------------------+------------------------------------+
                                     | HTTPS JSON / Multipart / PDF / XLSX
                                     v
+-------------------------------------------------------------------------+
|                  Catalyst AppSail Backend (main.py)                     |
|  Outer ASGI Wrapper (E:\originalam\main.py):                            |
|   - Immediate /health fast-path during lazy backend startup             |
|   - DB seed copy to /tmp/attendance_system.db on POSIX containers       |
|   - Auxiliary TCP port forwarders (8000 / 8080 / 9000)                  |
|                                                                         |
|  Core FastAPI App (E:\originalam\app\main.py):                          |
|   - 23 APIRouters mounted at /api/v1 + root /admin & /admin/export      |
|   - CORSMiddleware + Security Headers + ZGS Duplicate CORS Header Guard |
|   - 60s Background Asyncio Scheduler (Reminders, Scheduled Pushes, Sync)|
+------------------------------------+------------------------------------+
                                     |
        +----------------------------+----------------------------+
        v                            v                            v
+---------------+          +-------------------+        +-----------------+
| Domain Engines|          | Domain Services   |        | Recognition     |
| app/engines/  |          | app/services/     |        | ONNX Runtime    |
| - Policy      |          | - HOD Adv Reports |        | - SCRFD det_10g |
| - Attendance  |          | - Exports (XLSX/  |        | - ArcFace r50   |
| - Timetable   |          |   PDF/CSV)        |        | - Class Vector  |
| - Benchmark   |          | - Notifications     |        |   Cache         |
|               |          | - WebPush / FCM   |        | - Legacy dlib   |
+-------+-------+          +---------+---------+        +--------+--------+
        |                            |                           |
        +----------------------------+---------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
|               SQLAlchemy ORM & SQLite Persistence                       |
|  - 32 tables (alembic + runtime schema/index checks in database.py)     |
|  - PRAGMA foreign_keys=ON per connection                                |
|  - Single-file SQLite: attendance_system.db (13.89 MB local)            |
+-------------------------------------------------------------------------+
```

---

## 2. Deployment & URL Topology

| Environment | Component | Observed URL / Location | Live Health Status (2026-12-05) |
|---|---|---|---|
| **Production (Reference Only — Do NOT mutate)** | Backend API | `https://goonapi.catalystappsail.in` | Probed `/health` -> HTTP 400 (not modified) |
| **Development (Candidate Configured in `ApiConfig`)** | Backend API | `https://go-on-backend-50047625121.development.catalystappsail.in` | `HTTP 200` (`version: 2.2.20`) |
| **Development (Legacy URL in prompt)** | Backend API | `https://goonapp.development.catalystappsail.in` | `HTTP 400` (deprecated/inactive) |
| **Development (Catalyst Web Hosting)** | Flutter Web (`/app/`) | `https://go-on-60091639007.development.catalystserverless.in/app/` | `HTTP 200` (`version.json: 2.2.20+40`) |
| **Local Backend** | Uvicorn / FastAPI | `http://127.0.0.1:8000` (port `9000` in AppSail) | Tested via `TestClient` & local Uvicorn |

### Configuration Discrepancies Flagged in Phase One
1. **`app-config.json` vs `.catalystrc`**: `.catalystrc` sets active Catalyst environment to `Development` (`60091639007`), while `app-config.json` defines `"ENVIRONMENT": "production"`, `"DATABASE_URL": "sqlite:////tmp/attendance_system.db"`, and literal `"SECRET_KEY"`.
2. **`client/` vs `mobile/build/web/`**: Both contain identical `main.dart.js` (`2.2.20+40`), but `client/` sets `<base href="/app/">` and `"useLocalCanvasKit": false`, whereas `mobile/build/web/` sets `<base href="/">` and `"useLocalCanvasKit": true`. `client/models/face_recognition/` stores split ONNX chunks absent from `mobile/web/`.
3. **Firebase & Bundle IDs**: Android uses real `google-services.json` (`com.aifaceattendance.mobile_app`), while Web `firebase-messaging-sw.js` and iOS `GoogleService-Info.plist` still carry simulated placeholder Firebase keys (`AIzaSyDev...`) and iOS uses bundle ID `com.aifaceattendance.attendanceMarkerMobile`. Web Push in fact uses **W3C VAPID** (`goon-webpush.js` + `goon-webpush-sw.js`) rather than FCM.

---

## 3. Core Architecture Layers

### 3.1 Authentication, Session & Security (`app/api/deps.py`, `app/core/security.py`, `app/api/auth.py`)
- **JWT (`HS256`, 7-day expiry)**: Issued by `/api/v1/auth/login` or `/api/v1/auth/student/login`.
- **Token Transport**: Bearer `Authorization` header (mobile/API clients) + HTTP-only cookies `attendance_session` & `am_token` (Web Admin). Short query-token fallback allowed strictly for download/media routes.
- **Session Revocation**: `User.session_token` checked against `"REVOKED"`; `password_changed_at` invalidates pre-change tokens (`iat <= password_changed_at`); `locked_until` blocks locked accounts; `force_password_change` blocks protected routes outside `/auth/change-password`, `/auth/me`, `/auth/logout`.
- **MFA**: Optional RFC 6238 SHA-1 TOTP + single-use SHA-256 recovery codes (`app/core/totp.py`).
- **Support Mode Guard (`deps.py:139–163`)**: When an Admin has an active `read_only=True` `AdminSupportSession`, state-changing Admin endpoints return `403` except `/admin/support*` and `/auth*`.
- **RBAC Dependencies**: `require_admin` (`ADMIN`), `require_principal` (`PRINCIPAL`), `require_hod` (`HOD`), `require_faculty` (`FACULTY`, `ADMIN`, `HOD`, `PRINCIPAL`), `require_student` (`STUDENT`), plus scoped resolvers `get_current_hod_department` and `get_current_principal_institution`.

### 3.2 Domain Engines (`app/engines/`)
- **`timetable_engine.py`**: IST clock (`UTC+05:30`), 7-period daily institutional template (`P1` 09:10–10:00 to `P7` 15:20–16:10), active & upcoming slot resolution.
- **`policy_engine.py` (`AttendancePolicyEngine`)**: Centralized attendance calculations (`RECORD_BASED` vs `IMPACT_BASED`, `OD` calculation modes `COUNT_AS_PRESENT` / `EXCLUDE_FROM_DENOMINATOR` / `COUNT_SEPARATELY`, half-day derivation, shortage `< minimum_percentage` / `< 75.0%`, recovery projection).
- **`attendance_engine.py`**: Session start/active/mark/OD/complete, manual & advisor submission, substitution authorization, marker attribution (`resolve_attendance_marker` vs `resolve_attendance_modifier`).
- **`recognition/` (`scrfd_arcface.py`, `local_dlib.py`, `factory.py`)**: CPU ONNX Runtime SCRFD (`det_10g.onnx`) + 5-landmark Umeyama alignment + 512-d L2-normalized ArcFace (`w600k_r50.onnx`), cached in `RecognitionIndexManager`.

### 3.3 Flutter Frontend (`mobile/lib/`)
- **State Management**: `MultiProvider` with 10 `ChangeNotifierProvider`s (`ThemeService`, `AuthService`, `StudentService`, `FacultyService`, `BiometricEnrollmentService`, `AdminService`, `HodService`, `PrincipalService`, `NotificationService`, `SyncService`).
- **Navigation**: Imperative `Navigator` (`appNavigatorKey`) with role dispatch in `SplashScreen` / `LoginScreen` and queued deep-link routing in `NotificationService.navigateForData`.
- **Role Scope in Flutter**: Supports `STUDENT`, `FACULTY` (+ `isClassAdvisor`), `HOD`, `PRINCIPAL`, and `ADMIN` (Biometrics, Class Advisors, Notification Center). Full 19-tab Admin operations live in `app/templates/admin_panel.html` + `app/static/js/admin_app.js`.
