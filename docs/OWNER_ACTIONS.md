# GO-ON `v2.3.3` Owner Actions (Cannot Run Without Secrets or Live Access)

Automated checks were run locally using placeholders, throwaway certs/keystores, SQLite, and local PostgreSQL 16.2 (`pgserver`). The items below require owner credentials, external cloud consoles, or live production/phone custody and were **intentionally left unexecuted**:

1. **Rotate Exposed Credentials (Do First):**
   - Generate a new production `SECRET_KEY` (`>= 32` chars) in Zoho Catalyst AppSail.
   - Revoke & re-issue the Firebase Admin SDK service account JSON (`secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json` in pre-hardening history).
   - Regenerate `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY`.
   - Force password rotation for real accounts listed in `ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS.xlsx` and `GO_ON_MASTER_CREDENTIALS_2026.*`.
2. **Scrub Shared Git History (After Rotating):**
   - `6778995` and `7c2e16b` are present on `origin` / `organized-go-on`. Run the `git filter-repo` commands in [`docs/HISTORY_SCRUB_PLAN.md`](./HISTORY_SCRUB_PLAN.md) on a fresh mirror clone and instruct collaborators to re-clone.
3. **Restrict Client Firebase API Keys:**
   - Apply Android package + SHA-1, iOS bundle ID, and HTTPS referrer restrictions in Google Cloud Console per [`docs/FIREBASE_KEY_RESTRICTIONS.md`](./FIREBASE_KEY_RESTRICTIONS.md).
4. **Confirm TLS Certificate Rotation & Obtain Real SPKI Pins:**
   - Ask Zoho Catalyst AppSail **in writing** how and when TLS certificates/keys rotate on `goonapi.catalystappsail.in`.
   - Generate your owned standby backup keypair + CSR per [`docs/CERT_PINNING.md`](./CERT_PINNING.md), then verify `GOON_SPKI_PINS` live via `./scripts/check_pins_live.sh goonapi.catalystappsail.in "$GOON_SPKI_PINS"`.
5. **Provision Permanent Keystore & Managed PostgreSQL:**
   - Generate the production release keystore outside the repo in 2 independent backups (`docs/KEYSTORE_GUIDE.md`) and provision managed PostgreSQL (`DATABASE_URL` + `./scripts/backup_db.sh` + `scripts/migrate_sqlite_to_postgres.py`).
6. **Live Staging Verification & Pilot Execution (Android-Only Pilot):**
   - **Scope:** The initial `v2.3.x` rollout/pilot is **Android-only** (`app-release.apk`). iOS (`mobile/ios/`) shares the runtime Dart SPKI pinning engine and now fails release builds on missing/placeholder pins via `scripts/validate_spki_pins.sh`, **but has NOT been built, signed, or tested on macOS/iOS hardware**. Before ever shipping iOS, you will additionally need: macOS + Xcode 15+, Apple Developer Team ID + provisioning profile + `ExportOptions-*.plist`, removal of global `NSAllowsArbitraryLoads = true` in `mobile/ios/Runner/Info.plist`, a real `mobile/ios/Runner/GoogleService-Info.plist`, live `GOON_SPKI_PINS`, and physical iPhone pin-match/mismatch QA.
   - Against staging/production, run `scripts/verify_prod_readiness.py --strict-face-engine`, `scripts/smoke_test.py --write`, `scripts/timing_probe.py`, `scripts/post_deploy_check.py`, `scripts/post_launch_watch.py`, and execute the real-face classroom/department pilot (`docs/PILOT_PLAN.md`).
7. **Fast-Forward `main`, Tag `v2.3.3`, & Complete Go/No-Go:**
   - Follow [`FF_COMMANDS.md`](../FF_COMMANDS.md) and [`docs/GO_NO_GO.md`](./GO_NO_GO.md), then build the real signed APK via `./scripts/build_release_apk.sh --expected-tag v2.3.3` and restore QA phone settings per [`docs/DEPLOY_RUNBOOK.md`](./DEPLOY_RUNBOOK.md).
