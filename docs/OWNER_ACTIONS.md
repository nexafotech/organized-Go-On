# GO-ON `v2.3.2` (`2.3.2+44`) Owner Actions (Cannot Run Without Secrets or Live Access)

> **Important (`fix/web-notifications-bulkimport-ui` Update):** Notification sync/outbox, unified Web Push, and Bulk Import UI fixes (`WP1`–`WP4`) have been committed on branch `fix/web-notifications-bulkimport-ui` **without auto-bumping version `2.3.2+44`**. Any APK or `TEST_REPORT.md` artifact built from prior commit `1e7bbb4` is **STALE** relative to `fix/web-notifications-bulkimport-ui`. Decide whether to bump version before rebuilding the signed APK and review [`docs/NOTIF_PROD_DEPLOY_PLAN.md`](./NOTIF_PROD_DEPLOY_PLAN.md) before Web/AppSail deployment.

Automated checks passed (`0` failures across Flutter analyze/tests, SQLite, PostgreSQL 16.2 `pgserver`, and ops/security scripts — see [`release_artifacts/v2.3.2/TEST_REPORT.md`](../release_artifacts/v2.3.2/TEST_REPORT.md)) using placeholders, throwaway certs/keystores, SQLite, and local PostgreSQL 16.2. The items below require owner credentials, external cloud/Apple consoles, or live production/phone custody and remain **owner-only**:

1. **Rotate Exposed Credentials (Do First):**
   - Generate a new production `SECRET_KEY` (`>= 32` chars) in Zoho Catalyst AppSail.
   - Revoke & re-issue the Firebase Admin SDK service account JSON (`secrets/go-on-f0b90-firebase-adminsdk-fbsvc-8efb36e857.json` in pre-hardening history).
   - Regenerate `VAPID_PUBLIC_KEY` / `VAPID_PRIVATE_KEY` (also configure `VAPID_CLAIMS_EMAIL=mailto:...` in Catalyst AppSail env per [`docs/NOTIF_PROD_DEPLOY_PLAN.md`](./NOTIF_PROD_DEPLOY_PLAN.md); never bundle `secrets/` into deployment zips).
   - Force password rotation for real accounts listed in `ATTENDANCE_MARKER_ALL_ACCOUNT_CREDENTIALS.xlsx` and `GO_ON_MASTER_CREDENTIALS_2026.*`.
2. **Scrub Shared Git History (After Rotating):**
   - `6778995` and `7c2e16b` are present on `origin` / `organized-go-on`. Run the `git filter-repo` commands in [`docs/HISTORY_SCRUB_PLAN.md`](./HISTORY_SCRUB_PLAN.md) on a fresh mirror clone and instruct collaborators to re-clone.
3. **Restrict Client Firebase API Keys:**
   - Apply Android package + SHA-1, iOS bundle ID (`com.aifaceattendance.attendanceMarkerMobile`), and HTTPS referrer restrictions in Google Cloud Console per [`docs/FIREBASE_KEY_RESTRICTIONS.md`](./FIREBASE_KEY_RESTRICTIONS.md).
4. **Confirm TLS Certificate Rotation & Obtain Real SPKI Pins:**
   - Ask Zoho Catalyst AppSail **in writing** how and when TLS certificates/keys rotate on `goonapi.catalystappsail.in`.
   - Generate your owned standby backup keypair + CSR per [`docs/CERT_PINNING.md`](./CERT_PINNING.md), then verify `GOON_SPKI_PINS` live via `./scripts/check_pins_live.sh goonapi.catalystappsail.in "$GOON_SPKI_PINS"`.
5. **Provision Permanent Android Keystore & Managed PostgreSQL:**
   - Generate the permanent production Android release keystore **outside** the repo with 2 independent backups (`docs/KEYSTORE_GUIDE.md`) and supply `mobile/android/key.properties` or `GOON_KEYSTORE_*`. *(Signed APK for `v2.3.2+44` was **not** built here — owner action required.)*
   - Provision managed PostgreSQL (`DATABASE_URL`), run `./scripts/backup_db.sh` + `scripts/migrate_sqlite_to_postgres.py`, and rehearse a remote staging restore via `./scripts/restore_db.sh --allow-remote-nonprod`.
6. **Build Signed APK (`v2.3.2+44` or Bumped Version), Flutter Web CDN-Free Bundle & Sync `client/`:**
   - Run `./scripts/build_release_apk.sh --expected-tag v2.3.2` after fast-forwarding/tagging `v2.3.2` (or update version numbers first if bumping past `2.3.2+44`), record the resulting APK SHA-256 & byte size, and fill [`release_artifacts/v2.3.2/SUPER_ADMIN_UPDATE_ENTRY.md`](../release_artifacts/v2.3.2/SUPER_ADMIN_UPDATE_ENTRY.md) before publishing in `/admin` → **App Updates**. *(Previous `1e7bbb4` APKs are stale.)*
   - Build Flutter Web with `flutter build web --release --no-web-resources-cdn --dart-define=GOON_ENV=production` and sync `mobile/build/web/*` into `client/` (including self-unregistering `firebase-messaging-sw.js` and `goon-webpush-sw.js`) per [`docs/NOTIF_PROD_DEPLOY_PLAN.md`](./NOTIF_PROD_DEPLOY_PLAN.md).
7. **Live Staging Verification & Pilot Execution (Android-Only Pilot):**
   - **Scope:** Initial `v2.3.2` rollout/pilot is **Android-only** (`com.aifaceattendance.mobile_app`). Against staging/production, run `scripts/verify_prod_readiness.py --strict-face-engine`, `scripts/smoke_test.py --write`, `scripts/timing_probe.py`, `scripts/post_deploy_check.py`, `scripts/post_launch_watch.py`, and execute the real-face classroom/department pilot (`docs/PILOT_PLAN.md`), monitoring the first 72 hours per [`docs/MONITORING_AND_ROLLBACK.md`](./MONITORING_AND_ROLLBACK.md).
   - Restore QA phone accessibility/dev settings per `docs/DEPLOY_RUNBOOK.md`.
8. **iOS Release Prerequisites (Deferred / Not Built on Windows — No macOS Available):**
   - `mobile/ios/Runner/GoogleService-Info.plist` is currently a **placeholder** (`AIzaSyDev...`) and **must be replaced** from Firebase Console before any iOS build.
   - Both the Xcode `Validate SPKI Pins` build phase (`mobile/ios/Runner.xcodeproj/project.pbxproj`) and tightened ATS config (`NSAllowsArbitraryLoads = false` in `mobile/ios/Runner/Info.plist`) are **UNVERIFIED until built, archived, and tested on macOS with Xcode 15+**.
   - Supply macOS + Xcode 15+, Apple Developer Team ID + signing certs + provisioning profiles + `GOON_SPKI_PINS` (also add `GOON_SPKI_PINS` secret to `.github/workflows/build_ios.yml` if using GitHub Actions), build/sign per [`release_artifacts/v2.3.2/ios app version/README.md`](../release_artifacts/v2.3.2/ios%20app%20version/README.md), and verify live TLS pinning + ATS on a physical iPhone.
9. **Fast-Forward `main`, Tag `v2.3.2`, & Final Go/No-Go Sign-Off:**
   - Follow [`FF_COMMANDS.md`](../FF_COMMANDS.md) to fast-forward `main` to `fix/web-notifications-bulkimport-ui` (after reviewing `docs/NOTIF_PROD_DEPLOY_PLAN.md` and deciding on version bump) and create annotated tag `v2.3.2`, then sign [`docs/GO_NO_GO.md`](./GO_NO_GO.md).
