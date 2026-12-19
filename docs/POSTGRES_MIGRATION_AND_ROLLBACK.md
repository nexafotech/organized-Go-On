# GO-ON SQLite → PostgreSQL Migration & Rollback Guide (`SEC-002`)

## Pre-Migration Checklist
1. Take a timestamped, read-only backup of the source SQLite database (`cp attendance_system.db attendance_system_backup_YYYYMMDD.db`). Never run migration against the live DB directly.
2. Verify SHA-256 of the backup and store an off-host copy.
3. Provision a managed PostgreSQL 15+ instance (SSL enabled, daily automated snapshots, point-in-time recovery).
4. Set environment variables (never commit values):
   - `ENVIRONMENT=production`
   - `SECRET_KEY=<new 32+ char random secret>`
   - `DATABASE_URL=postgresql+psycopg2://<user>:<pass>@<host>:5432/<db>?sslmode=require`

## Migration Steps (Maintenance Window: 10–15 min)
1. Enable maintenance mode / stop write traffic to AppSail.
2. Run dry-run first:
   ```bash
   python scripts/migrate_sqlite_to_postgres.py --source ./attendance_system_backup.db --target "$DATABASE_URL" --dry-run
   ```
3. Run the actual migration:
   ```bash
   python scripts/migrate_sqlite_to_postgres.py --source ./attendance_system_backup.db --target "$DATABASE_URL"
   ```
   Confirm `[PASS] 100% row-count parity verified.`
4. Run the production readiness gate:
   ```bash
   python scripts/verify_prod_readiness.py
   ```
   Confirm exit code `0` (`0 FAIL(s)`).
5. Deploy updated backend pointing to `DATABASE_URL` and smoke-test:
   - Login (Student, Faculty, HOD, Principal, Admin)
   - Mark & submit test attendance, verify across dashboards
   - Generate PDF/Excel reports
   - Verify health endpoint returns `200`

## Rollback Plan (If Any Smoke Test Fails)
1. Immediately pause traffic / revert `DATABASE_URL` in Zoho Catalyst AppSail to the previous database endpoint (keep the intact SQLite backup untouched).
2. Restart AppSail so the previous SQLite snapshot serves read/write traffic again.
3. Inspect logs and preserve the failed PostgreSQL database for root-cause analysis (do **not** drop it until diagnosed).
4. Reconcile any rows written during the smoke-test window before scheduling the next migration attempt.
5. After rollback completes, re-run smoke checks on `/health`, login, and attendance read paths.
