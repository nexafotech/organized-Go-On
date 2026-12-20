# GO-ON `v2.3.3` Production Deployment Runbook

Complete deployment, verification, and rollback guide for **GO-ON `v2.3.3`** (branch `release/v2.3.3-final`, annotated tag `v2.3.3`).
**Never commit `.env`, keystores, database files, or raw credentials to Git.**

> **Pre-commit guard:** Install [`scripts/hooks/pre-commit-secrets.sh`](../scripts/hooks/pre-commit-secrets.sh) into `.git/hooks/pre-commit` on every developer workstation (`cp scripts/hooks/pre-commit-secrets.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit`).

---

## 1. Pre-Deploy Security Checklist & Secret Scan Summary

### Automated Secret & History Audit Findings
Before deploying to production, rotate every credential that appeared in pre-hardening repository history:

- **Rotated / Untracked in HEAD (must be rotated externally in consoles before `v2.3.3` launch):**
  - Earlier commits (`6778995`, `7c2e16b`, `99a051a`, `bc6499d`, `bcc6a59`) contained `ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS.xlsx`, `GO_ON_MASTER_CREDENTIALS_2026.csv`, `GO_ON_MASTER_CREDENTIALS_2026.xlsx`, `secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json`, and `secrets/vapid_public_key.txt`. Those files have been removed from HEAD and ignored via `.gitignore`. **Rotate first, scrub second** using [`docs/HISTORY_SCRUB_PLAN.md`](./HISTORY_SCRUB_PLAN.md) (`git filter-repo` on a fresh mirror clone after rotating all exposed credentials).
  - Commits `6dd003a`, `7279870`, `1f22af5`, `6778995` referenced client Firebase project config (`mobile/android/app/google-services.json:18`, `mobile/ios/Runner/GoogleService-Info.plist:10`, `mobile/web/firebase-messaging-sw.js:6`, `client/firebase-messaging-sw.js:6`). Follow [`docs/FIREBASE_KEY_RESTRICTIONS.md`](./FIREBASE_KEY_RESTRICTIONS.md) to restrict each key by package/SHA-1, bundle ID, and web HTTP referrer in Google Cloud Console.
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

### A. Android Signed Release APK (`v2.3.3`, with Live-Verified SPKI Pinning)
1. Confirm Catalyst AppSail's TLS certificate/key rotation policy in writing and prepare your release keystore outside the repo per [`docs/KEYSTORE_GUIDE.md`](./KEYSTORE_GUIDE.md) and [`docs/CERT_PINNING.md`](./CERT_PINNING.md).
2. Extract the live leaf SPKI pin and pair it with an owned offline backup key SPKI pin (`GOON_SPKI_PINS`), then verify live against `goonapi.catalystappsail.in` (`check_pins_live.sh` also runs automatically inside `build_release_apk.sh`):
   ```bash
   export GOON_SPKI_PINS="sha256/<LIVE_LEAF_BASE64>,sha256/<OWNED_BACKUP_BASE64>"
   ./scripts/check_pins_live.sh goonapi.catalystappsail.in "$GOON_SPKI_PINS"
   ```
3. Run dry-run preflight checks first, then build & verify the `v2.3.3` release APK cleanly from tag `v2.3.3`:
   ```bash
   ./scripts/build_release_apk.sh --dry-run --expected-tag v2.3.3
   ./scripts/build_release_apk.sh --expected-tag v2.3.3
   ```
   *(Gradle, Dart, and `build_release_apk.sh` all refuse placeholder pins, non-leaf matches, dirty trees, or in-repo keystores.)*
4. Record the `apksigner` certificate SHA-256 and APK SHA-256 printed by `build_release_apk.sh` into [`docs/GO_NO_GO.md`](./GO_NO_GO.md).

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
3. **Run live smoke suite & auth timing probe** (read-only first, or `--write` only on synthetic staging):
   ```bash
   BASE_URL="https://goonapi.catalystappsail.in" python scripts/smoke_test.py
   BASE_URL="https://goonapi.catalystappsail.in" python scripts/post_deploy_check.py --max-ms 3000

   # Verify login timing parity (median ratio <= 1.3; use dedicated synthetic probe accounts)
   GOON_PROBE_KNOWN_USERS="<synth_u1>,<synth_u2>,<synth_u3>,<synth_u4>" \
   GOON_PROBE_PASSWORD="<WrongSyntheticPassword>" \
     python scripts/timing_probe.py "https://goonapi.catalystappsail.in" --count 12
   ```
4. **Verify live pins, security headers & cookies:**
   - Re-run `./scripts/check_pins_live.sh goonapi.catalystappsail.in "$GOON_SPKI_PINS"` and confirm `< 30 days` expiry warning is absent.
   - `Content-Security-Policy` enforcing (not `Report-Only`).
   - `Strict-Transport-Security` present on HTTPS responses.
   - `Set-Cookie` carries `HttpOnly; SameSite=lax; Secure` (inspect flags only).
5. **Upload & publish signed `v2.3.3` APK** in Super Admin Console (`/admin` → **App Updates**):
   - Only publish after every gate in [`docs/GO_NO_GO.md`](./docs/GO_NO_GO.md) is checked green.
   - Upload signed `app-release.apk`, confirm package `com.aifaceattendance.mobile_app` + version metadata match the built `v2.3.3` APK, set `min_supported_version_code`, and publish.

---

## 6. Rollback Procedure

Execute immediately if `/health` fails, 5xx errors exceed 0.5%, or critical auth/attendance sync regressions appear:

1. **Application rollback:** Re-promote the previous known-good AppSail deployment in Zoho Catalyst Console (`AppSail > Deployments > Rollback`) and revert the web static bundle if updated.
2. **Database rollback:**
   - **Pre-traffic or zero-new-writes:** Switch `DATABASE_URL` back to the prior database snapshot / restore from the PostgreSQL dump created in Step 3 (`pg_restore` / `psql` into a clean DB or point-in-time recovery snapshot).
   - **Post-traffic:** Do **not** blindly overwrite PostgreSQL if live attendance writes happened after cutover; take a safety dump of PostgreSQL first, apply targeted remediation or restore snapshot while reconciling the delta window.
3. **Verify recovery:** Re-run `GET /health` (`200 OK`) and smoke-test Admin, Faculty, HOD, Principal, and Student logins.

---

## 7. Phone Settings to Verify After Testing

Before handing any QA/developer Android phone back to normal daily use or shipping `v2.3.3`, verify every setting below is restored cleanly:

- [ ] **Font scale:** Display / Accessibility font size & display size reset to **`1.0` / Default** (if tested at `1.3x` / `1.5x`).
- [ ] **Auto-rotation:** Orientation / auto-rotate setting restored to the user's normal preference.
- [ ] **Proxy & ADB port forwarding:** Wi-Fi manual HTTP proxy set back to **`None`**, and any `adb reverse` tunnels removed (`adb reverse --remove-all`).
- [ ] **Screen lock:** PIN / pattern / password / biometric lock-screen security turned **back ON** and tested.
- [ ] **USB debugging:** Turned **OFF** in **Developer options** (unless explicitly needed only on a dedicated engineering test phone).
- [ ] **Stay awake:** **Stay awake (screen never sleeps while charging)** turned **OFF** in **Developer options**.
- [ ] **Temporary QA packages:** Uninstall any temporary `.audit` debug package (`com.aifaceattendance.mobile_app.audit`), leaving only the production package signed with the real release keystore.
