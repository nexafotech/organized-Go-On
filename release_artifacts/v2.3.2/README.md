# GO-ON `v2.3.2` (`2.3.2+44`) Release Artifacts

**OWNER ACTION: signed APK not built** (real `GOON_SPKI_PINS` and an untracked production release keystore were not supplied in this environment; ran `./scripts/build_release_apk.sh --dry-run` against a local synthetic TLS server instead and verified all 5 preflight checks pass).
> **Stale artifact warning:** Prior artifacts/reports generated at `1e7bbb4` (`release/v2.3.5-readiness`) and any previously built APKs are **STALE**. Current verification on `fix/web-notifications-bulkimport-ui` is recorded at `1c89716` (`2.3.2+44` unbumped pending owner approval); see [`docs/NOTIF_PROD_DEPLOY_PLAN.md`](../../docs/NOTIF_PROD_DEPLOY_PLAN.md).

---

## Contents
- [`TEST_REPORT.md`](./TEST_REPORT.md) — Exact suite commands, counts (`0` failures), and SHA-256 checksums for all captured logs
- [`logs/`](./logs/) — Raw outputs from `flutter analyze`, `flutter test`, SQLite `pytest`, PostgreSQL 16 `pytest`, and release/ops script tests
- [`RELEASE_NOTES.md`](./RELEASE_NOTES.md) — User-facing summary of changes since `v2.3.1-final7`
- [`SUPER_ADMIN_UPDATE_ENTRY.md`](./SUPER_ADMIN_UPDATE_ENTRY.md) — Exact Admin UI / API field values for publishing `v2.3.2+44` (with `sha256_checksum` left as placeholder)
- [`ios app version/`](./ios%20app%20version/) — iOS release configuration snapshot, ATS/pinning status, `ExportOptions` snapshots, and Mac/Codemagic build guide (`NO IPA built on Windows`)

---

## Remaining Owner-Only Actions Before Publishing to Users
See [`docs/OWNER_ACTIONS.md`](../../docs/OWNER_ACTIONS.md) and [`docs/GO_NO_GO.md`](../../docs/GO_NO_GO.md) for the full checklist:
1. **Rotate exposed historical secrets** (`SECRET_KEY`, Firebase Admin SDK JSON, VAPID keys, historical spreadsheet account passwords) and restrict Firebase client API keys in Google Cloud Console.
2. **Scrub exposed git history** on origin per [`docs/HISTORY_SCRUB_PLAN.md`](../../docs/HISTORY_SCRUB_PLAN.md) after rotation.
3. **Provision managed PostgreSQL** and run checksummed backup + SQLite-to-PostgreSQL migration + live restore drill (`--allow-remote-nonprod` for staging).
4. **Confirm Catalyst TLS certificate rotation policy in writing**, generate an owned standby backup keypair + CSR (`docs/CERT_PINNING.md`), and verify `GOON_SPKI_PINS` live (`./scripts/check_pins_live.sh`).
5. **Create permanent Android release keystore outside Git** (`docs/KEYSTORE_GUIDE.md`) and build + sign `app-release.apk` with `./scripts/build_release_apk.sh --expected-tag v2.3.2`.
6. **Build Flutter Web cleanly** with `--no-web-resources-cdn`, deploy AppSail, run `scripts/smoke_test.py`, `scripts/post_launch_watch.py`, and `scripts/timing_probe.py`, then execute the consented classroom pilot (`docs/PILOT_PLAN.md`).
7. **iOS (Deferred / Not in Android Pilot):** Supply macOS + Xcode, replace placeholder `mobile/ios/Runner/GoogleService-Info.plist`, supply Apple signing certs/Team ID, and verify `Validate SPKI Pins` + `Info.plist` ATS on macOS & physical iPhone hardware.
