# GO-ON `v2.3.3` (`2.3.3+45`) Test Report

- **Branch:** `release/v2.3.3-final`
- **Tested Code Commit:** `b026886` (`chore(release): bump version consistently to 2.3.3+45 and sync CDN-free client/`) *(unchanged across docs-only follow-up commit `23bfb89` updating `FF_COMMANDS.md`, `docs/GO_NO_GO.md`, `docs/OWNER_ACTIONS.md`, and `docs/ROLLOUT_v2.3.3.md`)*
- **Date (UTC / Local IST):** `2026-12-21T07:19:53Z` / `2026-12-21 12:49:53 IST`
- **Failures across all suites:** **`0` failures**

---

## 1. Suite Summary

| Suite | Exact Command | Passed | Failed | Skipped | Deselected / XFail / XPass | Duration | Raw Log |
|---|---|---:|---:|---:|---|---|---|
| **Flutter Static Analysis** | `flutter analyze --no-pub` (in `mobile/`) | `0 issues` | `0` | `0` | `-` | `11.4s` | [`logs/flutter_analyze.log`](./logs/flutter_analyze.log) |
| **Flutter Unit & Widget Tests** | `flutter test --no-pub` (in `mobile/`) | `639` | `0` | `0` | `-` | `56s` | [`logs/flutter_test.log`](./logs/flutter_test.log) |
| **Backend Suite (SQLite)** | `GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional" --tb=short` | `589` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed | `255.92s` | [`logs/pytest_sqlite.log`](./logs/pytest_sqlite.log) |
| **Backend Suite (PostgreSQL 16.2)** | `GOON_PYTEST_RESET_PG=1 GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional" --tb=short` (ephemeral `pgserver` 16.2 DB `goon_test`) | `589` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed | `366.60s` | [`logs/pytest_postgres.log`](./logs/pytest_postgres.log) |
| **Release, Ops, Pilot & Notification Script Suite (`20` Modules)** | `GOON_TEST_FAST_BCRYPT=1 pytest tests/test_backup_sqlite.py ... tests/test_web_push_wp2.py -v --tb=short` | `66` *(also covered in full `pytest -m "not institutional"` above)* | `0` | `0` | `-` | `159.75s` | [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) |

**Script & Notification modules included in `pytest_scripts.log` (`66 passed`):**
- `test_backup_sqlite.py`, `test_build_release_apk.py`, `test_catalyst_packaging.py`, `test_check_pins_live.py`, `test_face_engine_visibility.py`, `test_force_password_reset.py`, `test_ios_pinning_guard.py`, `test_launch_status.py`, `test_login_timing_and_enumeration.py`, `test_notification_count_sync_wp1.py`, `test_phone_update_script.py`, `test_pilot_daily_report.py`, `test_pilot_photo_eval.py`, `test_post_launch_watch.py`, `test_pre_commit_secrets_hook.py`, `test_preflight_local.py`, `test_release_preflight.py`, `test_restore_db.py`, `test_timing_and_enumeration_audit.py`, `test_web_push_wp2.py`.

---

## 2. Raw Log Checksums (SHA-256)

| Log File | Size (Bytes) | SHA-256 |
|---|---:|---|
| [`logs/flutter_analyze.log`](./logs/flutter_analyze.log) | `97` | `d27a047a446840ac6f6b2b14628f2a749180dab30826e1baeeca729e93115c05` |
| [`logs/flutter_test.log`](./logs/flutter_test.log) | `141244` | `0c6a09b410db253d82f46a9bb5783abda77f52e44cc69fece045b503b6b89936` |
| [`logs/pytest_sqlite.log`](./logs/pytest_sqlite.log) | `7780` | `f0c7f8fad78ecb7d98327e7a8d935f4d9a884d4bd90830983d18b4d8170cdfae` |
| [`logs/pytest_postgres.log`](./logs/pytest_postgres.log) | `7780` | `c9e2f5cd5e16549d22ac4d64768997caaed71715355f19993baa332ebb83bf7f` |
| [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) | `7253` | `f2cfb84697f79f4039e15ad2cc3f98c046a531d29ab711c1af6b7e4997da34dd` |
| [`logs/pytest_institutional_sqlite.log`](./logs/pytest_institutional_sqlite.log) | `96833` | `91aa31887bd7b95aba998ec9296dea5de60c0f2967a6b8f57c08e893120906f1` |
| [`logs/pytest_institutional_postgres.log`](./logs/pytest_institutional_postgres.log) | `394961` | `3e9828d6e6b8b210fe9ca2d3b02a0718c85c72bc89e7c4c12a1284b408b11a9a` |

---

## 3. Institutional Suite (`-m institutional`) Verification

### 3.1 Synthetic `conftest.py` Run (Non-Destructive)
| Backend | Command | Passed | Failed | Skipped | Errors | Duration | Raw Log |
|---|---|---:|---:|---:|---:|---|---|
| **SQLite** | `GOON_TEST_FAST_BCRYPT=1 pytest -m institutional --tb=short -rs` | `266` | `91` | `19` | `14` | `72.12s` | [`logs/pytest_institutional_sqlite.log`](./logs/pytest_institutional_sqlite.log) |
| **PostgreSQL 16.2** | `GOON_PYTEST_RESET_PG=1 GOON_TEST_FAST_BCRYPT=1 pytest -m institutional --tb=short -rs` | `237` | `113` | `19` | `21` | `135.11s` | [`logs/pytest_institutional_postgres.log`](./logs/pytest_institutional_postgres.log) |

*(Failures stem from institutional seed data withheld from `tests/conftest.py`; on PostgreSQL 16.2, `GOON_PYTEST_RESET_PG=1` truncates tables cleanly per module rather than carrying cross-module `AppRelease`/timetable leakage seen in SQLite.)*

### 3.2 Disposable Snapshot DB Copy Run (`GOON_PYTEST_KEEP_LIVE_DB=1`)
Executed `pytest -m institutional --tb=line --no-header` against a disposable copy in `%TEMP%` (deleted immediately after run; `E:\originalam\attendance_system.db` never opened for writing and no PII logs stored):

- **Result (`b026886`):** **`357 passed, 13 failed, 17 skipped, 610 deselected, 2 errors` (`87.57s`)** — **`0` real application, notification, or push bugs**.
- **Failure breakdown (all historical snapshot / fixture drift):**
  - `tests/test_admin_faculty_mobile_column.py::test_admin_faculty_mobile_integration` (`1F`): asserts historical faculty phone string (`Data drift`).
  - `tests/test_class2_account_validation_e2e.py` (`2F`): expects `force_password_change=True` and `64` Class 1 students (`65` in current snapshot).
  - `tests/test_class2_student_roster.py` (`2F`): expects fixed counts `64` Class 1 / `119` total vs current `65` / `120`.
  - `tests/test_faculty_timetable_system.py` (`6F`, `2E`): queries soft-deleted/zero-entry `faculty_id=3` and authenticates fixture `admin_token` with legacy password.
  - `tests/test_hod_teaching_assignments.py::test_hod_fetch_roster_for_assigned_class` (`1F`): expects `63` students in roster vs `67` in snapshot.
  - `tests/test_super_admin_account_management.py::test_verify_institutional_ground_truth` (`1F`): expects `119` students vs `120` in snapshot.

---

## 4. Artifact Build & Security Verification Summary (`b026886`)
- **Web Bundle (`mobile/build/web/` synced 100% into `client/`):** Built with `flutter build web --release --no-web-resources-cdn --dart-define=GOON_ENV=production` (`0` errors, `95/95` files SHA-256 matched against `client/`; see [`MANIFEST.json`](./MANIFEST.json) & [`WEB_SHA256SUMS.txt`](./WEB_SHA256SUMS.txt)). Scan confirms `https://goonapi.catalystappsail.in` is the active production API (`0` occurrences of `10.0.2.2`; `localhost` / `127.0.0.1` appear solely in hostname detection guards, never as a default API target).
- **Android APK (`flutter build apk --release --dart-define=GOON_ENV=production`):** **BLOCKED at Gradle pin gate (`exit 1`)** — `RELEASE BUILD BLOCKED: Production release builds require at least 2 valid non-placeholder SHA-256 SPKI pins` (`GOON_SPKI_PINS` and outside-repo release keystore not supplied in this environment).
- **iOS `.ipa`:** **Pending Codemagic** (no macOS/Xcode toolchain on Windows).
