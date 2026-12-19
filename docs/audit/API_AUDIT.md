# GO-ON – Backend & API Audit

**Status:** Phase Eight Audit Complete (`2026-12-05`)

---

## 1. Environment & URL Verification (`Phase Two / Eight`)
- **Active Development Backend**: `https://go-on-backend-50047625121.development.catalystappsail.in` (`GET /health` -> `HTTP 200`, `version: 2.2.20`).
- **Active Development Web Frontend**: `https://go-on-60091639007.development.catalystserverless.in/app/` (Live Playwright confirmed all 5 roles authenticate and call `https://go-on-backend-50047625121.development.catalystappsail.in`).
- **Deprecated Development Host**: `https://goonapp.development.catalystappsail.in/health` -> `HTTP 400`.
- **Production Backend (Untouched)**: `https://goonapi.catalystappsail.in` (no writes performed).

## 2. Confirmed API & AuthZ Defects
1. **`app/api/admin_settings.py:297-302` (`BUG-012`)**: `PUT /api/v1/admin/settings/attendance-policy` accepts explicit `"calculation_mode": null` with `HTTP 200` instead of rejecting with `HTTP 400`.
2. **`app/api/faculty.py:162` (`BUG-018`)**: `GET /api/v1/faculty/attendance/roster/{id}` returns `HTTP 403` when called by `ADMIN` (observed live on `/roster/220`), whereas `/faculty/attendance/batch-recognize` and `/faculty/reports/*` allow `ADMIN`.
3. **`app/api/app_updates.py` & `app_releases` (`BUG-001`)**: `GET/HEAD /api/v1/app-updates/download/id/31` and `/39` redirect to `https://go-on-60091639007.development.catalystserverless.in/app/downloads/go-On-v2.2.19-code39.apk` which returns `HTTP 404`; `admin_app.js:16083, 16111` references nonexistent `/api/v1/updates/download/release/{id}` fallback.
4. **`app/api/auth.py:711-718` & `app/core/deps.py:92-109` & `app/core/security.py:32` (`BUG-014`)**:
   - Integer-second `iat` race causes `token_issued_at <= pwd_changed` (`401`) within the same second.
   - `/change-password` sets `session_token = "REVOKED"`, causing Flutter `AuthService.changePassword` to fail on immediate `/auth/me` (`401`).
5. **`app/core/config.py:56` (`BUG-004`)**: Production mode generates ephemeral random `SECRET_KEY` rather than raising `RuntimeError` (`test_production_secret_key_safeguard` fails).
6. **`app/api/admin_web.py:15` & `app/api/sync.py` (`BUG-004`)**: Unauthenticated `GET /admin/` HTML shell and unauthenticated `GET /api/v1/sync/status` & `/stream`.
7. **`app/api/principal.py` & `app/api/admin_enrollment.py` & `app/api/admin.py` & `app/api/faculty.py` (`BUG-010`, `BUG-013`)**: Soft-delete leaks (`is_deleted == False` omitted) and missing `SessionStatus.CANCELLED` exclusions across dashboard stats, biometric summary, class advisors overview, faculty reports, and Principal endpoints.
8. **`app/api/notifications.py` & `app/services/*` (`BUG-006`)**: Web Push `NO_TOKENS`/`FAILED` reporting mismatch, duplicate Next-Class Web Push, missing `/app/` icon path scoping, unauthenticated `pushsubscriptionchange` in `goon-webpush-sw.js:170`.
