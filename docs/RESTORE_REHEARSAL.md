# GO-ON PostgreSQL Backup & Restore Rehearsal (`v2.3.4`)

Documenting end-to-end verification of `scripts/backup_db.sh` paired with [`scripts/restore_db.sh`](../scripts/restore_db.sh) and [`tests/test_restore_db.py`](../tests/test_restore_db.py).

---

## 1. Restore Safeguards Implemented (`scripts/restore_db.sh`)

```bash
./scripts/restore_db.sh [--allow-remote-nonprod] [--i-know-this-is-prod] <dump_file> <target_db_url>
```

1. **Mandatory SHA-256 verification:** Reads `<dump_file>.sha256` and compares its recorded SHA-256 digest against `<dump_file>` before touching any database. Missing or mismatched checksums fail immediately (`exit 1`).
2. **Production & remote safety interlocks:** Parses `<target_db_url>` without printing credentials.
   - Localhost targets (`127.0.0.1`, `localhost`, `::1`, local socket) are allowed by default unless they look like production.
   - Remote (non-localhost) staging/test targets require `--allow-remote-nonprod` (`exit 3` if omitted).
   - Any URL or `ENVIRONMENT=production`/`prod` matching production markers (`prod`, `production`, `live`, `catalyst`, `rds.amazonaws`, `supabase`, `neon.tech`, `azure`, `cloud`, `goonapi`) is **refused (`exit 3`) even when `--allow-remote-nonprod` is passed**, unless `--i-know-this-is-prod` is explicitly specified.
3. **Clean restore (`pg_restore`):** Executes `pg_restore --clean --if-exists --no-owner --no-privileges --exit-on-error`.
4. **Post-restore verification (`psql`):**
   - Queries exact row counts for **`users`**, **`students`**, **`attendance_records`**, and **`class_sessions`** (the codebase tables corresponding to users, students, attendance, and sessions).
   - Verifies **`0` orphaned foreign-key rows** across `students.user_id -> users.id`, `attendance_records.student_id -> students.id`, and `attendance_records.session_id -> class_sessions.id`.

---

## 2. Local PostgreSQL 16 Rehearsal Results

Automated end-to-end verification in `tests/test_restore_db.py::test_backup_and_restore_postgres_e2e_and_safety_guards` against an isolated local PostgreSQL 16 (`pgserver`) instance:

- **Source DB (`goon_src_test`) seeded counts:** `users=3`, `students=2`, `attendance_records=2`, `class_sessions=1`.
- **Backup (`scripts/backup_db.sh`):** Produced compressed `pg_dump --format=custom` archive (`goon_pg_*.dump`) + `.sha256` sidecar (`exit 0`).
- **Safety guard checks:**
  - Restoring into `postgresql://user:pass@prod-db.catalyst.internal:5432/goon_prod` without `--i-know-this-is-prod`: **REFUSED (`exit 3`)** with `--i-know-this-is-prod` prompt.
  - Restoring with tampered `.sha256`: **REFUSED (`exit 1`)** with `SHA-256 mismatch`.
- **Restore into fresh empty DB (`goon_restore_target`):**
  - `PASS: SHA-256 verified`
  - `pg_restore` completed with `exit 0`
  - Restored counts verified identical (`users: 3`, `students: 2`, `attendance_records: 2`, `class_sessions: 1`)
  - Foreign-key integrity checks: `orphan_students_user_id=0`, `orphan_attendance_student_id=0`, `orphan_attendance_session_id=0`
- **Overall result:** `tests/test_restore_db.py` **PASSED (`2 passed`)**.

---

## 3. Realistic Scale Rehearsal (5,000 Students / 200,000 Attendance Records)

Executed against an ephemeral local PostgreSQL 16 (`pgserver`) instance populated in a temporary directory (`%TEMP%`, kept out of Git) with synthetic institutional-scale data (`50` faculty users + `5,000` student users across `100` classes, `40` days × `100` classes = `4,000` sessions, `200,000` attendance records):

| Metric | Observed Result |
|---|---|
| **Dataset Scope (Synthetic Only)** | `users`: `5,050` · `students`: `5,000` · `class_sessions`: `4,000` · `attendance_records`: `200,000` |
| **Backup Dump Size (`pg_dump -Fc -Z9`)** | `1,326,593` bytes (`1.27 MiB`) + `.sha256` sidecar |
| **Backup Duration (`scripts/backup_db.sh`)** | `1.36 s` |
| **Restore + Verify Duration (`scripts/restore_db.sh`)** | `3.93 s` (`pg_restore` + SHA-256 check + row-count query + 3 FK integrity checks) |
| **Restored Row Counts (`goon_scale_dst`)** | `users=5,050`, `students=5,000`, `attendance_records=200,000`, `class_sessions=4,000` (100% parity) |
| **FK Integrity Checks (`goon_scale_dst`)** | `orphan_students_user_id=0`, `orphan_attendance_student_id=0`, `orphan_attendance_session_id=0` |

---

## 4. Staging / Production Cutover Restore Drill Command

Run this drill into a disposable staging database **before** cutover (never against production without a fresh pre-restore snapshot and `--i-know-this-is-prod`; use `--allow-remote-nonprod` for remote staging servers):

```bash
# 1. Take a checksummed dump
DATABASE_URL="$STAGING_SRC_DB_URL" ./scripts/backup_db.sh --out-dir ./tmp_backups

# 2. Restore into an empty staging verification database (add --allow-remote-nonprod if non-localhost)
./scripts/restore_db.sh --allow-remote-nonprod ./tmp_backups/goon_pg_<STAMP>.dump "postgresql://user:pass@staging-db.internal:5432/goon_restore_drill"

# 3. Point verify_prod_readiness.py or smoke_test.py at goon_restore_drill to confirm app-level reads/logins
```
