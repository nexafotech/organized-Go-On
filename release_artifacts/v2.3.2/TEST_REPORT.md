# GO-ON `v2.3.2` (`2.3.2+44`) Test Report

- **Branch:** `release/v2.3.4-final`
- **Tested Commit:** `0c8c5d0` (`chore(release): bump version consistently to 2.3.2+44`)
- **Date (UTC / Local IST):** `2026-12-20T14:27:55Z` / `2026-12-20 19:57:55 IST`
- **Failures across all suites:** **`0` failures**

---

## 1. Suite Summary

| Suite | Exact Command | Passed | Failed | Skipped | Deselected / XFail / XPass | Duration | Raw Log |
|---|---|---:|---:|---:|---|---|---|
| **Flutter Static Analysis** | `flutter analyze --no-pub` (in `mobile/`) | `0 issues` | `0` | `0` | `-` | `14.4s` | [`logs/flutter_analyze.log`](./logs/flutter_analyze.log) |
| **Flutter Unit & Widget Tests** | `flutter test --no-pub` (in `mobile/`) | `637` | `0` | `0` | `-` | `64s` | [`logs/flutter_test.log`](./logs/flutter_test.log) |
| **Backend Suite (SQLite)** | `GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional"` | `567` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed | `199.27s` | [`logs/pytest_sqlite.log`](./logs/pytest_sqlite.log) |
| **Backend Suite (PostgreSQL 16.2)** | `GOON_PYTEST_RESET_PG=1 GOON_TEST_FAST_BCRYPT=1 pytest -m "not institutional"` (ephemeral `pgserver` 16.2 DB `goon_test`) | `567` | `0` | `3` | `389` deselected, `16` xfailed, `2` xpassed | `198.27s` | [`logs/pytest_postgres.log`](./logs/pytest_postgres.log) |
| **Release & Ops Script Tests** | `GOON_TEST_FAST_BCRYPT=1 pytest tests/test_check_pins_live.py tests/test_build_release_apk.py tests/test_login_timing_and_enumeration.py tests/test_timing_and_enumeration_audit.py tests/test_restore_db.py tests/test_pre_commit_secrets_hook.py tests/test_ios_pinning_guard.py tests/test_post_launch_watch.py -v` | `24` | `0` | `0` | `-` | `85.70s` | [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) |

**Script coverage included in `pytest_scripts.log` (`24 passed`):**
- **SPKI Live Pin Check:** `tests/test_check_pins_live.py` (`3 passed`)
- **APK Release Build `--dry-run` & Keystore/Tag Guards:** `tests/test_build_release_apk.py` (`1 passed`)
- **Auth Timing Parity & `scripts/timing_probe.py`:** `tests/test_login_timing_and_enumeration.py` (`3 passed`) + `tests/test_timing_and_enumeration_audit.py` (`5 passed`)
- **PostgreSQL 16 Backup/Restore & Non-Prod/Prod Guards:** `tests/test_restore_db.py` (`2 passed`)
- **Pre-Commit Secrets Hook:** `tests/test_pre_commit_secrets_hook.py` (`1 passed`)
- **iOS SPKI Pin Guard, `Info.plist` Strict HTTPS ATS & `project.pbxproj` Check:** `tests/test_ios_pinning_guard.py` (`5 passed`)
- **Post-Launch Live Watcher (Mocks + Live `uvicorn` E2E):** `tests/test_post_launch_watch.py` (`4 passed`)

---

## 2. Raw Log Checksums (SHA-256)

| Log File | Size (Bytes) | SHA-256 |
|---|---:|---|
| [`logs/flutter_analyze.log`](./logs/flutter_analyze.log) | `200` | `3420834ea00fad0fe3419f1dfb9e4d5bd315b4ba5953fd245c1438f3061d6cbe` |
| [`logs/flutter_test.log`](./logs/flutter_test.log) | `283626` | `888e51d89ae8da08d67cabb0976b7b607684beb61247b015d9c195cf2e690628` |
| [`logs/pytest_sqlite.log`](./logs/pytest_sqlite.log) | `14752` | `d18d4cc1b56fec34597738ba374d1a89e26c97b571165a8f307aa00617614c3c` |
| [`logs/pytest_postgres.log`](./logs/pytest_postgres.log) | `7375` | `cbd1e7d86dd3feaf222437a6f3dbbb57be2cce1f31d9177e1d222837a1db0965` |
| [`logs/pytest_scripts.log`](./logs/pytest_scripts.log) | `5918` | `6ead1d129f228b66821c5724eca942dd03286663d5801446f55ac971befb18c0` |

---

## 3. Known Out-of-Scope / Environment Exclusions

- **`-m institutional` (`389` tests):** Deselected here because that marker targets institutional DB data / legacy live-environment suites rather than the isolated synthetic suite.
- **`3` skipped unit tests (`test_avatar_system.py`, `test_phase11_notifications.py`, `test_system_health_and_openapi.py`):** Pre-existing conditional skips in those modules.
- **macOS / Xcode iOS native build & physical iPhone TLS runtime:** **UNVERIFIED** (no macOS host or Apple signing credentials available in this Windows workspace).
