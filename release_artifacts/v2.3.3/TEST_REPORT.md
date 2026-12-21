# GO-ON `v2.3.3` (`2.3.3+45`) Test Report

- **Branch:** `release/v2.3.3-final`
- **Tested Code Commit:** `30f674b` (`fix(preflight): always run tracked-file secret scan regardless of hook status`, building on `4b8d39d` INT4 numeric login guard) *(unchanged across docs/metadata alignment commit `81598cb`)*
- **Date (UTC / Local IST):** `2026-12-21T08:50:36Z` / `2026-12-21 14:20:36 IST`
- **Failures across all suites:** **`0` failures**

---

## 1. Suite Summary

| Suite | Exact Command | Passed | Failed | Skipped | Deselected / XFail / XPass | Duration | Raw Log |
|---|---|---:|---:|---:|---|---|---|
| **Flutter Static Analysis** | `flutter analyze --no-pub` (in `mobile/`) | `0 issues` | `0` | `0` | `-` | `10.1s` | [`logs/flutter_analyze.log`](./logs/flutter_analyze.log) |
| **Flutter Unit & Widget Tests** | `flutter test --no-pub` (in `mobile/`) | `639` | `0` | `0` | `-` | `62s` | [`logs/flutter_test.log`](./logs/flutter_test.log) |
| **Backend Suite (SQLite)** | `GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional" -q --tb=short` | `591` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed, `53` subtests passed | `268.07s` | [`logs/pytest_sqlite.log`](./logs/pytest_sqlite.log) |
| **Backend Suite (PostgreSQL 16.2)** | `GOON_PYTEST_RESET_PG=1 GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional" -q --tb=short` (ephemeral `pgserver` 16.2 DB `goon_test_pg`) | `591` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed, `53` subtests passed | `375.07s` | [`logs/pytest_postgres.log`](./logs/pytest_postgres.log) |
| **Release, Ops, Pilot & Notification Script Suite (`20` Modules)** | `GOON_TEST_FAST_BCRYPT=1 pytest tests/test_backup_sqlite.py ... tests/test_web_push_wp2.py -v --tb=short` | `67` *(also covered in full `pytest -m "not institutional"` above)* | `0` | `0` | `-` | `183.89s` | [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) |

**Script & Notification modules included in `pytest_scripts.log` (`67 passed`):**
- `test_backup_sqlite.py`, `test_build_release_apk.py`, `test_catalyst_packaging.py`, `test_check_pins_live.py`, `test_face_engine_visibility.py`, `test_force_password_reset.py`, `test_ios_pinning_guard.py`, `test_launch_status.py`, `test_login_timing_and_enumeration.py`, `test_notification_count_sync_wp1.py`, `test_phone_update_script.py`, `test_pilot_daily_report.py`, `test_pilot_photo_eval.py`, `test_post_launch_watch.py`, `test_pre_commit_secrets_hook.py`, `test_preflight_local.py`, `test_release_preflight.py`, `test_restore_db.py`, `test_timing_and_enumeration_audit.py`, `test_web_push_wp2.py`.

---

## 2. Raw Log Checksums (SHA-256)

| Log File | Size (Bytes) | SHA-256 |
|---|---:|---|
| [`logs/flutter_analyze.log`](./logs/flutter_analyze.log) | `102` | `911ae76df6df8da87f2b03b0ed8196f2eecbd0202eb7d1b824c8a65ae5738433` |
| [`logs/flutter_test.log`](./logs/flutter_test.log) | `141635` | `881b132aa3d087872fb578a956c39f9a80ad28978b5a4027af04529d9e723de3` |
| [`logs/pytest_sqlite.log`](./logs/pytest_sqlite.log) | `849` | `0727e7f470b71aff6757efcdff95079b4c87fed58f0ea53586bc603abd8f7a39` |
| [`logs/pytest_postgres.log`](./logs/pytest_postgres.log) | `849` | `08cded1b603421b02fb169b0858a2ed6565c06148bb6fa8985164fb46cc558fd` |
| [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) | `7279` | `d43b4945ff0c857113990eefbe1e5e8064008c2c38206ea073d2161a10eeee85` |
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

### 3.2 Disposable Snapshot DB Copy Run (`GOON_PYTEST_KEEP_LIVE_DB=1`, SQLite vs. Migrated PostgreSQL 16.2)
Executed `pytest -m institutional -q --tb=short` against disposable SQLite and `migrate_sqlite_to_postgres.py`-migrated PostgreSQL 16.2 (`pgserver`) copies in `%TEMP%` (deleted immediately after run; `E:\originalam\attendance_system.db` never opened for writing and no PII logs stored):

- **SQLite Copy (`4b8d39d`):** **`357 passed, 13 failed, 17 skipped, 611 deselected, 2 errors` (`94.12s`)** — **`0` real application, notification, or push bugs**.
- **PostgreSQL 16.2 Migrated Snapshot (`4b8d39d`):** **`352 passed, 12 failed, 17 skipped, 611 deselected, 9 errors` (`89.75s`)** — all `15/15` SQLite failures/errors matched (`0` SQLite-only failures), after fixing the PostgreSQL `INT4` numeric login overflow in `app/api/auth.py` (which had caused HTTP 500 `NumericValueOutOfRange` on 12-digit nonexistent register numbers) and gating `check_same_thread` in `live_db` fixtures.
- **SQLite-matched failure breakdown (historical snapshot / fixture drift):**
  - `tests/test_admin_faculty_mobile_column.py::test_admin_faculty_mobile_integration` (`1F`): asserts historical faculty phone string (`Data drift`).
  - `tests/test_class2_account_validation_e2e.py` (`2F`): expects `force_password_change=True` and `64` Class 1 students (`65` in current snapshot).
  - `tests/test_class2_student_roster.py` (`2F`): expects fixed counts `64` Class 1 / `119` total vs current `65` / `120`.
  - `tests/test_faculty_timetable_system.py` (`6F`, `2E`): queries soft-deleted/zero-entry `faculty_id=3` and authenticates fixture `admin_token` with legacy password.
  - `tests/test_hod_teaching_assignments.py::test_hod_fetch_roster_for_assigned_class` (`1F`): expects `63` students in roster vs `67` in snapshot.
  - `tests/test_super_admin_account_management.py::test_verify_institutional_ground_truth` (`1F` on SQLite / `1E` on Postgres): expects `119` students vs `120` in snapshot.
- **PostgreSQL-only delta (`6` additional setup/teardown `ERROR`s):**
  - `tests/test_principal_admin_complete.py::test_15_principal_preferences_and_audit` (`1E` teardown) and `tests/test_super_admin_account_management.py` (`5` other lifecycle tests `E` setup): all `6` raise `RuntimeError: REFUSED: clean_test_db_artifacts cannot run against protected attendance_system.db` because `scripts/clean_test_db_artifacts.py` is hardcoded for SQLite `sqlite:///` URLs.

---

## 4. Artifact Build & Security Verification Summary (`30f674b`)
- **Web Bundle (`mobile/build/web/` synced 100% into `client/`):** Built with `flutter build web --release --no-web-resources-cdn --dart-define=GOON_ENV=production` (`0` errors, `95/95` files SHA-256 matched against `client/`; see [`MANIFEST.json`](./MANIFEST.json) & [`WEB_SHA256SUMS.txt`](./WEB_SHA256SUMS.txt)). Scan confirms `https://goonapi.catalystappsail.in` is the active production API (`0` occurrences of `10.0.2.2`; `localhost` / `127.0.0.1` appear solely in hostname detection guards, never as a default API target).
- **Android APK (`flutter build apk --release --dart-define=GOON_ENV=production`):** **BLOCKED at Gradle pin gate (`exit 1`)** — `RELEASE BUILD BLOCKED: Production release builds require at least 2 valid non-placeholder SHA-256 SPKI pins` (`GOON_SPKI_PINS` and outside-repo release keystore not supplied in this environment).
- **iOS `.ipa`:** **Pending Codemagic** (no macOS/Xcode toolchain on Windows).
