# GO-ON Production Deployment Runbook

Complete deployment, verification, and rollback guide for **GO-ON** (`v2.3.1+43`, branch `release/v2.3.2-hardening`).
**Never commit `.env`, keystores, database files, or raw credentials to Git.**

---

## 1. Pre-Deploy Security Checklist & Secret Scan Summary

### Automated Secret & History Audit Findings
Before deploying to production, rotate every credential that appeared in pre-hardening repository history:

- **Rotated / Untracked in HEAD (must be rotated externally in consoles before launch):**
  - Earlier commits (`6778995`, `7c2e16b`, `99a051a`, `bc6499d`, `bcc6a59`) contained `ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS.xlsx`, `GO_ON_MASTER_CREDENTIALS_2026.csv`, `GO_ON_MASTER_CREDENTIALS_2026.xlsx`, `secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json`, and `secrets/vapid_public_key.txt`. Those files have been removed from HEAD and ignored via `.gitignore`. **Rotate** the Firebase Admin SDK service account JSON, Web Push VAPID key pair, and all non-synthetic account passwords before go-live.
  - Commits `6dd003a`, `7279870`, `1f22af5`, `6778995` referenced client Firebase project config (`mobile/android/app/google-services.json`, `mobile/ios/Runner/GoogleService-Info.plist`, `mobile/web/firebase-messaging-sw.js`, `client/firebase-messaging-sw.js`, `scripts/generate_token_registration_results_and_pdf.py`). Restrict the Firebase Web/Android/iOS API keys in Google Cloud Console by package name/SHA-1, bundle ID, and HTTPS referrer domain.
- **Confirmed Benign in HEAD:**
  - `scripts/security_audit_test_suite.py:504` contains a deliberately forged static JWT test fixture (`FAKE_SIGNATURE_TAMPERED`).
  - `lib/`, `docs/`, `.env.example`, `.env.production.template`, and test fixtures contain only placeholder DSNs (`user:pass@host`) or upstream third-party library docstrings.
- **Runtime Guards Active:**
  - `.gitignore` excludes `.env`, `.env.*`, `*.pem`, `*.key`, `*.jks`, `*.keystore`, `*.p12`, `key.properties`, `secrets/`, `*firebase-adminsdk*.json`, `*service_account*.json`, `GO_ON_MASTER_CREDENTIALS_*`, `ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS*`, and `*.db`/`*.sqlite*`.
  - `Settings.validate_production_configuration()` fails startup if `ENVIRONMENT=production` lacks a `>= 32`-char non-default `SECRET_KEY` or a non-`/tmp` persistent `DATABASE_URL`.

---

## 2. Required Production Environment Variables

Configure these in **Zoho Catalyst AppSail Environment Variables** (names only — inject real values exclusively in Catalyst Console):

| Variable | Required Value / Format | Notes |
|---|---|---|
| `ENVIRONMENT` | `production` | Enables strict startup validation, enforcing CSP, HSTS, `Secure` cookies |
| `SECRET_KEY` | `>= 32` random high-entropy characters | Generate via `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `DATABASE_URL` | `postgresql+psycopg2://<user>:<pass>@<host>:5432/<db>?sslmode=require` | Managed PostgreSQL (never SQLite `/tmp/`) |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated exact HTTPS web origins | e.g. `https://go-on.nexafotech.com,https://<app-domain>` |
| `CORS_ORIGINS` | Same exact HTTPS web origins | Must match frontend hosting domains |
| `COOKIE_SECURE` | `true` | Automatically true when `ENVIRONMENT=production` |
| `FIREBASE_CREDENTIALS_JSON` or `FIREBASE_CREDENTIALS_PATH` | Rotated Firebase Admin SDK service account JSON | Required for Android/Web FCM push |
| `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` / `VAPID_CLAIMS_SUB` | Rotated ECDSA VAPID keys + `mailto:...` | Required for Web Push delivery |
| `ALLOW_MOCK_FACE_ENGINE` | `false` (or unset) | Never enable mock recognition in production |
| `FACE_MODEL_BASE_URL` | Bundled or controlled HTTPS model store URL | Used if SCRFD/ArcFace `.onnx` models are loaded remotely |

---

## 3. Database Backup & SQLite → PostgreSQL Cutover

1. **Snapshot the source database safely** (never migrate a live active file directly):
   ```bash
   ./scripts/backup_db.sh --sqlite ./attendance_system.db --out-dir ./backups
   ```
   Verify the generated `.sha256` file alongside the snapshot.
2. **Dry-run migration** against the managed PostgreSQL database:
   ```bash
   python scripts/migrate_sqlite_to_postgres.py \
     --source ./backups/sqlite_<timestamp>.db \
     --target "$DATABASE_URL" \
     --dry-run
   ```
3. **Execute migration** into an empty PostgreSQL database:
   ```bash
   python scripts/migrate_sqlite_to_postgres.py \
     --source ./backups/sqlite_<timestamp>.db \
     --target "$DATABASE_URL"
   ```
   Confirm `[PASS] 100% row-count parity verified.`
4. **Configure recurring PostgreSQL backups:**
   Run daily off-host dumps via:
   ```bash
   DATABASE_URL="$PROD_DATABASE_URL" ./scripts/backup_db.sh --out-dir /secure/backups
   ```

---

## 4. Build Production Artifacts

### A. Android Signed Release APK (with SPKI Certificate Pinning)
1. Prepare release keystore per [`docs/KEYSTORE_GUIDE.md`](./KEYSTORE_GUIDE.md).
2. Extract primary & backup TLS SPKI hashes per [`docs/CERT_PINNING.md`](./CERT_PINNING.md).
3. Build & verify signature:
   ```bash
   export GOON_SPKI_PINS="sha256/<PRIMARY_BASE64>,sha256/<BACKUP_BASE64>"
   ./scripts/build_release_apk.sh
   ```
   *(Gradle and Dart both refuse production release builds if placeholder pins remain.)*

### B. Flutter Web Release (Self-Hosted CanvasKit — Zero CDN Calls)
```bash
cd mobile
flutter build web --release \
  --no-web-resources-cdn \
  --dart-define=GOON_ENV=production
```

---

## 5. Pre-Flight Gate, Deploy & Post-Deploy Smoke Check

1. **Run readiness gate** inside deployment env:
   ```bash
   ENVIRONMENT=production python scripts/verify_prod_readiness.py --strict-face-engine
   ```
   Expect `0` `[FAIL]` lines.
2. **Deploy backend + Admin console + Flutter Web** to Zoho Catalyst AppSail:
   ```bash
   catalyst deploy --only appsail
   ```
3. **Run live smoke suite** (read-only first, or `--write` only on synthetic staging):
   ```bash
   BASE_URL="https://goonapi.catalystappsail.in" python scripts/smoke_test.py
   BASE_URL="https://goonapi.catalystappsail.in" python scripts/post_deploy_check.py --max-ms 3000
   ```
4. **Verify security headers & cookies** in Chrome DevTools / `curl -I`:
   - `Content-Security-Policy` enforcing (not `Report-Only`).
   - `Strict-Transport-Security` present on HTTPS responses.
   - `Set-Cookie` carries `HttpOnly; SameSite=lax; Secure` (inspect flags only).
5. **Upload & publish signed APK** in Super Admin Console (`/admin` → **App Updates**):
   - Upload signed `app-release.apk`, confirm extracted `versionCode=43`, `versionName=2.3.1`, `com.aifaceattendance.mobile_app`, set `min_supported_version_code`, and publish.

---

## 6. Rollback Procedure

Execute immediately if `/health` fails, 5xx errors exceed 0.5%, or critical auth/attendance sync regressions appear:

1. **Application rollback:** Re-promote the previous known-good AppSail deployment in Zoho Catalyst Console (`AppSail > Deployments > Rollback`) and revert the web static bundle if updated.
2. **Database rollback:**
   - **Pre-traffic or zero-new-writes:** Switch `DATABASE_URL` back to the prior database snapshot / restore from the PostgreSQL dump created in Step 3 (`pg_restore` / `psql` into a clean DB or point-in-time recovery snapshot).
   - **Post-traffic:** Do **not** blindly overwrite PostgreSQL if live attendance writes happened after cutover; take a safety dump of PostgreSQL first, apply targeted remediation or restore snapshot while reconciling the delta window.
3. **Verify recovery:** Re-run `GET /health` (`200 OK`) and smoke-test Admin, Faculty, HOD, Principal, and Student logins.
