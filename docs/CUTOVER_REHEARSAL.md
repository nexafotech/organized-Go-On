# GO-ON Production Cutover Rehearsal Report (Synthetic Local Stand-In)

> **Scope & Safety Notice:** This rehearsal executed strictly on **synthetic local stand-ins** (a freshly seeded synthetic SQLite database and an ephemeral local PostgreSQL 16.2 `pgserver` database `goon_cutover_drill`). No production server, network service, or real database (`E:\Go-On project\attendance_system.db`) was read or modified.

- **Rehearsal Date:** `2026-12-20T17:26Z`
- **Target Branch:** `release/v2.3.5-readiness`
- **Source Dataset (Synthetic):** `31` tables (`502` users, `500` students, `1` faculty, `1` class section, `1` subject, `1` period, `1` faculty assignment, `1` timetable entry, `5` class sessions, `2,500` attendance records; SQLite file size `1,294,336` bytes / `1.23 MiB`).
- **Local Target Engine:** PostgreSQL `16.2` (`pgserver`, `PGSSLMODE=disable` for local loopback stand-in only; production uses `sslmode=require`).

---

## 1. Exact Steps Executed (`DEPLOY_RUNBOOK.md`) & Measured Timings

| Step | Runbook Procedure & Exact Command Pattern | Duration | Result | Output Artifacts / Counts |
|---|---|---:|---|---|
| **1. SQLite Hot Snapshot** | `./scripts/backup_db.sh --sqlite <synth_source.db> --out-dir <backups>` | `0.38s` | **PASS (`rc=0`)** | `1,294,336` bytes snapshot + `.sha256` sidecar |
| **2. Migration Dry-Run** | `python scripts/migrate_sqlite_to_postgres.py --source <snapshot.db> --target <pg_uri> --dry-run` | `0.71s` | **PASS (`rc=0`)** | Inspected `31` tables, `0` rows written (`DRY-RUN`) |
| **3. Live SQLite → Postgres Migration** | `python scripts/migrate_sqlite_to_postgres.py --source <snapshot.db> --target <pg_uri>` | `2.64s` | **PASS (`rc=0`)** | Created `31` tables, copied rows in FK order, reset sequences, `100% row-count parity verified` (`0` mismatches) |
| **4. Post-Migration Postgres Backup** | `DATABASE_URL=<pg_uri> PGSSLMODE=disable ./scripts/backup_db.sh --out-dir <pg_backups>` | `0.69s` | **PASS (`rc=0`)** | Custom-format compressed `pg_dump` (`178,478` bytes) + `.sha256` sidecar |
| **5. Production Readiness Gate** | `ENVIRONMENT=production SECRET_KEY=<synth_47c> DATABASE_URL=<pg_uri> FIREBASE_CREDENTIALS_PATH=<synth_file> VAPID_PUBLIC_KEY=... VAPID_PRIVATE_KEY=... python scripts/verify_prod_readiness.py --strict-face-engine` | `1.97s` | **PASS (`rc=0`)** | **`11/11 PASS, 0 WARN, 0 FAIL`** (`DB_CONNECTIVITY: 31 tables`, `FACE_ENGINE: ScrfdArcFaceRecognitionEngine`, `FIREBASE_CONFIG: PASS`) |
| **Total Rehearsal Cutover Time (Steps 1–5)** | Sequential end-to-end cutover | **`6.39s`** | **PASS** | Synthetic end-to-end parity & strict gate verified |

---

## 2. Script Defect Found & Fixed During Rehearsal

Running the exact `DEPLOY_RUNBOOK.md` steps locally uncovered two defects in [`scripts/verify_prod_readiness.py`](../scripts/verify_prod_readiness.py):

1. **`FIREBASE_CREDENTIALS_PATH` was ignored (Runbook vs Validator mismatch):**
   - **Observed:** Setting `FIREBASE_CREDENTIALS_PATH` per `DEPLOY_RUNBOOK.md` §2 (and `app/services/fcm_service.py`) produced `[WARN] FIREBASE_CONFIG: Not set in env`, because `verify_prod_readiness.py` checked only `FIREBASE_CREDENTIALS_JSON` and `GOOGLE_APPLICATION_CREDENTIALS`.
   - **Fix:** Updated `scripts/verify_prod_readiness.py` to check `FIREBASE_CREDENTIALS_PATH` (verifying file existence on disk when path-based), matching `fcm_service.py`.
2. **Incomplete production SQLite guard & un-disposed probe engine:**
   - **Observed:** `verify_prod_readiness.py` only rejected `/tmp/` and `sqlite:///./`, which would let `sqlite:///C:/...` or `sqlite:////app/...` pass under `ENVIRONMENT=production`; the probe SQLAlchemy engine also stayed open at exit.
   - **Fix:** Disallowed all `sqlite` schemes in `ENVIRONMENT=production` (`db_url.lower().startswith("sqlite")`) and added `eng.dispose()` in a `finally` block.
   - **Regression test:** Added `test_verify_prod_readiness_firebase_path_and_sqlite_rejection` in [`tests/test_face_engine_visibility.py`](../tests/test_face_engine_visibility.py).

---

## 3. Production Carry-Over Notes

- **Real dataset scaling:** Production `attendance_system.db` (`~13.9 MB`) is ~10.7× larger than the `1.29 MB` synthetic fixture; network latency to managed PostgreSQL will also apply, so budget a ~2–5 minute maintenance window during live cutover.
- **SSL requirement:** Production MUST keep `sslmode=require` on `DATABASE_URL` and default `PGSSLMODE=require` in `scripts/backup_db.sh` (only the local loopback rehearsal used `PGSSLMODE=disable`).
