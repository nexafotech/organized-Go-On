# GO-ON `v2.3.2` (`2.3.2+44`) Release Go / No-Go Gate Checklist

**Rule:** Do **NOT** publish the signed APK to users in Super Admin (`/admin` → App Updates) or promote production until [`scripts/release_preflight.py`](../scripts/release_preflight.py) returns **`VERDICT: GO`** (`exit 0`, run with `--live`) and every gate below is **GREEN** (`PASS`).

```bash
python scripts/release_preflight.py --live
```

| # | Release Gate | Verification Method / Evidence Required | Status |
|---|---|---|---|
| 1 | **Automated Code & DB Tests Green** | `flutter analyze --no-pub` (`0` issues), `flutter test --no-pub` (`639` passed, `0` failed), SQLite (`589` passed, `0` failed), PostgreSQL 16.2 (`589` passed, `0` failed), plus WP1/WP2 notification sync/outbox, preflight, phone-update, password-reset (`401`), and readiness unit tests (`TEST_REPORT.md` + `release_preflight.py` `Tests` gate). Archived in [`release_artifacts/v2.3.2/TEST_REPORT.md`](../release_artifacts/v2.3.2/TEST_REPORT.md). *(Note: prior `1e7bbb4` report & pre-WP1 APKs are stale.)* | `[x] PASS (updated on fix/web-notifications-bulkimport-ui)` |
| 2 | **Live SPKI Pins Verified** | `./scripts/check_pins_live.sh goonapi.catalystappsail.in "$GOON_SPKI_PINS"` exits `0` matching the **live leaf certificate**, expiry warning `< 30 days` is clear, backup pin is an **owned** offline keypair, and Zoho Catalyst AppSail's cert/key rotation schedule is confirmed in writing (`docs/CERT_PINNING.md`). | `[ ] OWNER ACTION` |
| 3 | **Release Keystore & APK Signature Verified** | APK rebuilt cleanly from current branch/tag via `./scripts/build_release_apk.sh --expected-tag v2.3.2` using the permanent release keystore stored **outside** the repo and backed up in **2 independent locations** (`docs/KEYSTORE_GUIDE.md`; APKs prior to `fix/web-notifications-bulkimport-ui` are **STALE**). `apksigner verify --print-certs` confirms institutional DN (not Debug); APK SHA-256 recorded below and in `release_artifacts/v2.3.2/SUPER_ADMIN_UPDATE_ENTRY.md`. | `[ ] OWNER ACTION (stale pre-WP1 APK must be rebuilt)` |
| 4 | **Backup SHA-256, Migration & Restore Verified** | Fresh pre-cutover snapshot taken with `./scripts/backup_db.sh` and `.sha256` verified off-host; `scripts/migrate_sqlite_to_postgres.py` reports `[PASS] 100% row-count parity verified`; staging restore drill passed via `./scripts/restore_db.sh --allow-remote-nonprod`. | `[ ] OWNER ACTION (local 200k PG16 rehearsal PASS)` |
| 5 | **Exposed Secrets Rotated & Firebase Keys Restricted** | New `SECRET_KEY` (`>= 32` chars), rotated Firebase Admin SDK JSON, rotated `VAPID_PRIVATE_KEY` / `VAPID_PUBLIC_KEY` / `VAPID_CLAIMS_EMAIL` (`docs/NOTIF_PROD_DEPLOY_PLAN.md`), and rotated passwords from historical spreadsheets applied in Catalyst env; Android/iOS/Web Firebase client keys restricted in Google Cloud Console (`docs/FIREBASE_KEY_RESTRICTIONS.md`); history scrub scheduled (`docs/HISTORY_SCRUB_PLAN.md`). | `[ ] OWNER ACTION` |
| 6 | **Strict Face Recognition Engine Verified** | `ENVIRONMENT=production python scripts/verify_prod_readiness.py --strict-face-engine` exits `0` (`PASS FACE_ENGINE`, `ALLOW_MOCK_FACE_ENGINE` disabled). | `[ ] OWNER ACTION` |
| 7 | **Staging Smoke Test, Watch & Timing Parity Green** | `python scripts/smoke_test.py --write` (on synthetic staging), `python scripts/post_deploy_check.py --max-ms 3000`, `python scripts/post_launch_watch.py <url>`, and `python scripts/timing_probe.py <staging_url> --count 12` (`ratio <= 1.3`) all exit `0`. | `[ ] OWNER ACTION` |
| 8 | **Real-Face Classroom & Dept Pilot Signed Off (Android-Only)** | Consented classroom photo pilot (`docs/PILOT_PLAN.md`, `scripts/pilot_photo_eval.py`) passes with **`0` false accepts**; 1–2 week single-department pilot (`scripts/pilot_daily_report.py`) reports `0` data-loss / `5xx` blockers. | `[ ] OWNER ACTION` |
| 9 | **QA Phone Restored & Re-Tested** | Phone settings checklist verified in `docs/DEPLOY_RUNBOOK.md` (font scale, rotation, proxy off, screen lock on, USB debugging off, Stay awake off). | `[ ] OWNER ACTION` |

### Release Metadata Sign-Off
- **Release Tag / Branch:** `v2.3.2` (`2.3.2+44`, branch `fix/web-notifications-bulkimport-ui` — `1e7bbb4` artifacts/APKs stale until rebuilt after owner merge/version decision)
- **Automated Gate (`python scripts/release_preflight.py --live`):** `________________ (GO / NO-GO)`
- **Signed APK Path & SHA-256:** `________________________________________________`
- **Backup DB File & SHA-256:** `________________________________________________`
- **Signer Certificate SHA-256:** `________________________________________________`
- **Owner Decision:** `[ ] GO` &nbsp;&nbsp; `[ ] NO-GO` &nbsp;&nbsp; **Date / Initials:** `________________`
