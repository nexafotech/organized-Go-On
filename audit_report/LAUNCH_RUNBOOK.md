# GO-ON Production Launch Runbook (`v2.3.1+43`)

Short, step-by-step checklist for the owner before public launch. **Never commit secrets or real DB files.**

---

## 1. Pre-Launch Owner Actions (P0 Blockers — `SEC-001..003`)

- [ ] **Generate and set a strong `SECRET_KEY` (≥ 32 chars) in Catalyst Production env:**
  ```powershell
  python -c "import secrets; print(secrets.token_urlsafe(48))"
  ```
- [ ] **Rotate exposed credentials (`SEC-003`):**
  - [ ] Revoke & recreate Firebase Admin SDK service account JSON in Firebase Console.
  - [ ] Regenerate Web Push VAPID key pair (`VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY`).
  - [ ] Rotate any real admin/faculty/student default passwords referenced in `GO_ON_MASTER_CREDENTIALS_2026.*`.
- [ ] **Configure Catalyst Production Environment Variables (NAMES ONLY — never commit values):**
  - `ENVIRONMENT` = `production`
  - `SECRET_KEY` = *(new random ≥ 32-char value)*
  - `DATABASE_URL` = *(managed PostgreSQL connection URL, e.g. `postgresql+psycopg2://...`)*
  - `CSRF_TRUSTED_ORIGINS` = *(comma-separated exact HTTPS origins, e.g. `https://<your-web-domain>`)*
  - `CORS_ORIGINS` = *(same exact HTTPS origins)*
  - `FIREBASE_CREDENTIALS_PATH` or `FIREBASE_SERVICE_ACCOUNT_JSON` = *(new rotated key)*
  - `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_CLAIMS_SUB` = *(new rotated keys)*
  - `ALLOW_MOCK_FACE_ENGINE` = *(unset / `false`)*
- [ ] **Verify Android release signing (owner-supplied keystore ONLY):**
  - Create `mobile/android/key.properties` with `storeFile`, `storePassword`, `keyAlias`, `keyPassword` (OR set `GOON_KEYSTORE_PATH`, `GOON_KEYSTORE_PASSWORD`, `GOON_KEY_ALIAS`, `GOON_KEY_PASSWORD`).
  - Keep `mobile/android/key.properties` and `.jks`/`.keystore` **outside Git** and backed up securely.

---

## 2. Backup & SQLite → PostgreSQL Migration (`SEC-002`)

- [ ] **Take an immutable timestamped backup of the current SQLite database:**
  ```powershell
  $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
  Copy-Item E:\originalam\attendance_system.db "E:\backups\attendance_system-$stamp.db" -Force
  Get-FileHash "E:\backups\attendance_system-$stamp.db" -Algorithm SHA256
  ```
- [ ] **Dry-run migration (read-only inspection, writes nothing):**
  ```powershell
  python scripts/migrate_sqlite_to_postgres.py --source "E:\backups\attendance_system-$stamp.db" --target $env:DATABASE_URL --dry-run
  ```
- [ ] **Run real migration into empty managed PostgreSQL database:**
  ```powershell
  python scripts/migrate_sqlite_to_postgres.py --source "E:\backups\attendance_system-$stamp.db" --target $env:DATABASE_URL
  ```
  *Confirm output ends with `[PASS] 100% row-count parity verified`.*
- [ ] **Run production readiness gate before flipping traffic:**
  ```powershell
  $env:ENVIRONMENT="production"
  python scripts/verify_prod_readiness.py
  ```

> **Measured Rehearsal Result (Pass 16 — Disposable Copy Only, `13.89 MB` SQLite → PostgreSQL 16.2):**
> - `--dry-run`: **`0.694 s`**, exit `0`, `0` warnings.
> - Real migration: **`4.336 s`**, exit `0`, **`0` warnings**, **`31` tables**, **`20,954` rows** migrated.
> - Verification: **`0` row-count mismatches**, **`0` key-column SHA-256 checksum mismatches** across all `31` tables.
> - Note: **`alembic_version`** exists only in SQLite (`only_sqlite=['alembic_version']`) and is intentionally skipped because it is not part of `Base.metadata.sorted_tables`; stamp Alembic manually on PostgreSQL only if you adopt Alembic migrations post-cutover.
> - Post-migration checks against isolated app instance on migrated PG copy: `verify_prod_readiness.py` **`10/10` passed/warned (`0` FAIL)**, `scripts/smoke_test.py --write` **`25/25` PASS**, `scripts/post_deploy_check.py --max-ms 4000` **`12/12` PASS**.
> - Temp DB copy and temp PostgreSQL data directory were deleted immediately after rehearsal.

---

## 3. Release URL Resolution & Build Commands

### Exact `ApiConfig.resolveBaseUrl()` Decision Table (`mobile/lib/core/config/api_config.dart`)

| Build Mode | `GOON_ENV` | `--dart-define=API_BASE_URL` | Web Origin | Resolved Backend URL |
|---|---|---|---|---|
| **Release Native (`kReleaseMode=true`)** | `production` or `development` | *(omitted)* | N/A | **`https://goonapi.catalystappsail.in`** (NEVER falls back to dev!) |
| **Release Native (`kReleaseMode=true`)** | `production` | `https://go-on-backend-...development...` | N/A | **`https://goonapi.catalystappsail.in`** (blocked accidental dev override!) |
| **Release Native (`kReleaseMode=true`)** | `production` or `development` | `https://<staging-host>` | N/A | **`https://<staging-host>`** (explicit staging override allowed) |
| **Release Web (`kReleaseMode=true, kIsWeb`)** | any | *(omitted)* | `https://...development...` | **`https://goonapi.catalystappsail.in`** (never implicit dev fallback!) |
| **Release Web (`kReleaseMode=true, kIsWeb`)** | any | *(omitted)* | `https://<prod-host>` | **`https://goonapi.catalystappsail.in`** |
| **Debug Native (`kReleaseMode=false`)** | `development` | *(omitted)* | N/A | `https://go-on-backend-50047625121.development.catalystappsail.in` |
| **Debug Web (`kReleaseMode=false, kIsWeb`)** | any | *(omitted)* | `http://127.0.0.1:8080` | `http://127.0.0.1:8000` (local dev convenience) |

### Build Commands (Self-Hosted — Zero External CDNs)

- [ ] **Production Android APK (signed; fails fast if signing config missing):**
  ```powershell
  cd E:\originalam\mobile
  $env:GOON_REQUIRE_RELEASE_SIGNING="true"
  flutter build apk --release --dart-define=GOON_ENV=production
  ```
- [ ] **Staging Android APK (explicit HTTPS staging override):**
  ```powershell
  cd E:\originalam\mobile
  $env:GOON_REQUIRE_RELEASE_SIGNING="true"
  flutter build apk --release --dart-define=API_BASE_URL=https://<your-staging-api-domain>
  ```
- [ ] **Flutter Web Release Build (`--no-web-resources-cdn` mandatory for `PERF-WEB-001`):**
  ```powershell
  cd E:\originalam\mobile
  flutter build web --release --no-web-resources-cdn --dart-define=API_BASE_URL=https://<your-api-domain>
  ```

---

## 3B. App Update Publishing Guide (Signed `v2.3.1+43` APK)

1. **Where to Upload:** Log into the Super Admin Console (`/admin`) → **App Updates** tab (backed by `POST /api/v1/admin/app-updates/upload`, max 150 MB `.apk` only; staging validates SHA-256, package `com.aifaceattendance.mobile_app`, `versionCode`, and `versionName`).
2. **Required Fields when Publishing (`POST /api/v1/admin/app-updates/publish`):**
   - `stage_id` (returned automatically by upload)
   - `version_code` / `version_name` (extracted automatically from the signed APK: **`43`** / **`2.3.1`**)
   - `min_supported_version_code` (set to oldest version allowed to keep running; users below are prompted to update)
   - `is_mandatory` (`false` for gradual rollout, `true` to block usage until updated)
   - `release_notes` (plain-English summary shown to users)
   - `send_notifications` (`true` dispatches FCM push if active device tokens exist; records truthful `NO_TOKENS` if none)
   - `platform` (`android`)
3. **How the Mobile App Detects & Installs It (`mobile/lib/services/app_update_service.dart`):**
   - On startup/check, calls `GET /api/v1/app-updates/latest?current_version_code=<code>&current_version_name=<name>&platform=android`.
   - Verifies `packageName == com.aifaceattendance.mobile_app` and runs client-side `AppVersionService.isReleaseNewer(...)`.
   - Downloads via resumable `GET /api/v1/app-updates/download/{version_code}` (HTTP `206 Range` supported) and opens Android package installer (`REQUEST_INSTALL_PACKAGES`).

---

## 4. Deploy & Post-Deploy Smoke Tests

- [ ] Deploy backend (`app/`), Admin static assets (`app/static/`, `app/templates/`), and Flutter Web build (`mobile/build/web/`) to Catalyst.
- [ ] **Verify security headers & HTTPS:**
  - `Content-Security-Policy` enforcing (no `-Report-Only`)
  - `Strict-Transport-Security` present
  - `Set-Cookie` includes `HttpOnly; SameSite=lax; Secure` (names/flags only — never paste cookie values)
- [ ] **Smoke-test all 5 roles:**
  - [ ] **Admin:** Login → refresh page (stays signed in, `0` JWTs in `localStorage`/`sessionStorage`) → `Ctrl+K` search → logout → refresh (stays signed out).
  - [ ] **Faculty:** Login → open active period → mark 1 test student Present/Absent/OD → submit → refresh & confirm persisted.
  - [ ] **HOD:** Overview (`Pending` when 0 marked, not `0%`), Students filter & Excel/PDF export, Timetable (`1 Class` grammar), My Teaching mark flow.
  - [ ] **Principal:** Overview, Departments, Attendance (Shortage Alert), College PDF/Excel exports return HTTP `200` in `< 2s`.
  - [ ] **Student:** Login → Dashboard (`CSE • Semester 5`, no duplicate `Sem`) → Attendance tab shows updated record → push notification received on test device.
  - [ ] **CSRF check:** Confirm cross-origin cookie `POST` with `Origin: https://evil.example` returns `403`.

---

## 5. Rollback Procedure

- [ ] If any critical defect appears after deploy:
  1. Revert Catalyst `DATABASE_URL` back to the pre-migration read-only backup (or previous DB snapshot) **only if no new production writes exist**; otherwise restore PG point-in-time backup.
  2. Redeploy the previous known-good Catalyst container / Flutter Web bundle.
  3. Confirm `/health` returns `200` and spot-check Admin + Faculty login.
  4. Keep the failed deploy logs (redacted) for root-cause analysis.

---

## 6. First 48-Hour Monitoring Checklist

- [ ] **HTTP 5xx rate** — alert if `> 0.5%` or any `InvalidColumnReference` / `ProgrammingError` / `OperationalError` in backend logs.
- [ ] **HTTP 401 / 403 spikes** — watch for unexpected CSRF `403`s (misconfigured `CSRF_TRUSTED_ORIGINS` or proxy `X-Forwarded-*` headers) or broken session cookie refreshes.
- [ ] **DB connection pool** — watch for pool exhaustion (`pool_size=10, max_overflow=20`); check slow queries (`> 1s`).
- [ ] **FCM / Web Push delivery** — verify `0` repeated token errors or missing-key crashes.
- [ ] **Attendance sync accuracy** — spot-check 2 classes/day comparing Faculty submission → HOD summary → Principal dashboard → Student view.
- [ ] **Client errors** — check browser console for `0` CSP violations and Android crash logs for startup/logout errors.

---

## 7. Classroom Photo Pilot Protocol (Pre-Rollout Recognition Gate)

- [ ] **Consent:** Written opt-in from participating students & faculty; clear retention/deletion date for pilot photos.
- [ ] **Sample Size:** 10–15 students enrolled across 2–3 lighting angles; capture 3 classroom group photos (front, side, angled) per session for 3 sessions.
- [ ] **Pass Criteria:**
  - **Wrong identities (false positives):** **`0` tolerated** (strict hard gate).
  - **Minimum recognition rate:** **To be decided by owner** before starting pilot (e.g. target % recorded prior to test).
  - **Unrecognized faces:** Must remain **`Unmarked`** (never auto-marked Absent).
  - **Timing per image:** Log end-to-end recognition latency (upload + inference + match) per photo; note P50 and P95 ms.
- [ ] **What to Log (no raw photos/PII in repo):** Photo count, enrolled count, detected faces, matched count, false positives (`0` required), manual overrides, latency per image (ms), lighting condition.

---

## 8. Controlled Pilot Plan (1–2 Weeks, Single Department)

- [ ] **Scope:** 1 department (e.g. 2–4 classes), 1 HOD, 3–5 faculty, students opted in.
- [ ] **Daily Checks (Days 1–10):**
  - Confirm manual + batch-photo attendance counts match class paper roll sheets for 2 random sessions/day.
  - Check push notification delivery on 2 Android phones + 1 browser tab.
  - Collect 1-minute feedback from faculty on speed, landscape usability, and error messages.
  - Export daily PDF/Excel report as HOD and Principal; verify parity and `< 2s` latency.
- [ ] **Go / No-Go Exit Criteria:** Zero data loss, zero wrong-identity recognitions, zero 5xx errors over 5 consecutive teaching days, owner signs off on recognition rate and UX.
