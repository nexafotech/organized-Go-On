# GO-ON `v2.3.3` Release Go / No-Go Gate Checklist

**Rule:** Do **NOT** publish the signed APK to users in Super Admin (`/admin` → App Updates) or promote production until every gate below is **GREEN** (`PASS`).

| # | Release Gate | Verification Method / Evidence Required | Status |
|---|---|---|---|
| 1 | **Automated Code & DB Tests Green** | `flutter analyze --no-pub` (`0` issues), `flutter test --no-pub` (`0` failures), and backend `pytest -m "not institutional"` passing on both SQLite & PostgreSQL *(2 offline `:8000` tests verified separately via `smoke_test.py` against a live server)*. | `[ ]` |
| 2 | **Live SPKI Pins Verified** | `./scripts/check_pins_live.sh goonapi.catalystappsail.in "$GOON_SPKI_PINS"` exits `0` matching the **live leaf certificate**, expiry warning `< 30 days` is clear, backup pin is an **owned** offline keypair, and Zoho Catalyst AppSail's cert/key rotation schedule is confirmed in writing (`docs/CERT_PINNING.md`). | `[ ]` |
| 3 | **Release Keystore & APK Signature Verified** | APK built cleanly via `./scripts/build_release_apk.sh --expected-tag v2.3.3` using the permanent release keystore stored **outside** the repo and backed up in **2 independent locations** (`docs/KEYSTORE_GUIDE.md`). `apksigner verify --print-certs` confirms institutional DN (not Debug); APK SHA-256 checksum recorded below. | `[ ]` |
| 4 | **Backup SHA-256 & Migration Verified** | Fresh pre-cutover snapshot taken with `./scripts/backup_db.sh` and `.sha256` verified off-host; `scripts/migrate_sqlite_to_postgres.py` reports `[PASS] 100% row-count parity verified`. | `[ ]` |
| 5 | **Exposed Secrets Rotated & Firebase Keys Restricted** | New `SECRET_KEY` (`>= 32` chars), rotated Firebase Admin SDK JSON, rotated VAPID keys, and rotated passwords from historical spreadsheets applied in Catalyst env; Android/iOS/Web Firebase client keys restricted in Google Cloud Console (`docs/FIREBASE_KEY_RESTRICTIONS.md`); history scrub scheduled (`docs/HISTORY_SCRUB_PLAN.md`). | `[ ]` |
| 6 | **Strict Face Recognition Engine Verified** | `ENVIRONMENT=production python scripts/verify_prod_readiness.py --strict-face-engine` exits `0` (`PASS FACE_ENGINE`, `ALLOW_MOCK_FACE_ENGINE` disabled). | `[ ]` |
| 7 | **Staging Smoke Test & Timing Parity Green** | `python scripts/smoke_test.py --write` (on synthetic staging), `python scripts/post_deploy_check.py --max-ms 3000`, and `python scripts/timing_probe.py <staging_url> --count 12` (`ratio <= 1.3`) all exit `0`. | `[ ]` |
| 8 | **Real-Face Classroom & Dept Pilot Signed Off** | Consented classroom photo pilot (`docs/PILOT_PLAN.md`, `scripts/pilot_photo_eval.py`) passes with **`0` false accepts**; 1–2 week single-department pilot (`scripts/pilot_daily_report.py`) reports `0` data-loss / `5xx` blockers. | `[ ]` |
| 9 | **QA Phone Restored & Re-Tested** | Phone settings checklist verified in `docs/DEPLOY_RUNBOOK.md` (font scale, rotation, proxy off, screen lock on, USB debugging off, Stay awake off). | `[ ]` |

### Release Metadata Sign-Off
- **Release Tag / Commit:** `v2.3.3` (`release/v2.3.3-final`)
- **Signed APK Path & SHA-256:** `________________________________________________`
- **Backup DB File & SHA-256:** `________________________________________________`
- **Signer Certificate SHA-256:** `________________________________________________`
- **Owner Decision:** `[ ] GO` &nbsp;&nbsp; `[ ] NO-GO` &nbsp;&nbsp; **Date / Initials:** `________________`
