# GO-ON First 48 Hours — Monitoring & Rollback Guide

Use this runbook immediately after deploying the audited `v2.3.1+43` release (after completing `SEC-001`, `SEC-002`, and `SEC-003` in `OWNER_ACTIONS.md`).

---

## 1. Quick Automated Check

Run `scripts/post_deploy_check.py` every **2 hours during Day 1** and every **6 hours during Day 2** (credentials come strictly from environment variables — never commit or print them):

```powershell
$env:GOON_CHECK_BASE_URL       = "https://<YOUR_PROD_DOMAIN>"
$env:GOON_CHECK_ADMIN_USER     = "<ADMIN_TEST_USER>"
$env:GOON_CHECK_ADMIN_PASS     = "<ADMIN_TEST_PASS>"
$env:GOON_CHECK_PRINCIPAL_USER = "<PRINCIPAL_TEST_USER>"
$env:GOON_CHECK_PRINCIPAL_PASS = "<PRINCIPAL_TEST_PASS>"
$env:GOON_CHECK_HOD_USER       = "<HOD_TEST_USER>"
$env:GOON_CHECK_HOD_PASS       = "<HOD_TEST_PASS>"
$env:GOON_CHECK_FACULTY_USER   = "<FACULTY_TEST_USER>"
$env:GOON_CHECK_FACULTY_PASS   = "<FACULTY_TEST_PASS>"
$env:GOON_CHECK_STUDENT_USER   = "<STUDENT_TEST_USER>"
$env:GOON_CHECK_STUDENT_PASS   = "<STUDENT_TEST_PASS>"

python scripts/post_deploy_check.py --max-ms 2000 --log-file "<PATH_TO_SERVER_LOG>"
```

Exit code `0` = all checks passed. Exit code `1` = investigate the failing row immediately.

---

## 2. What to Watch & Rollback-Worthy Thresholds

| Signal | Healthy Target | Warning (Investigate) | Rollback-Worthy (Stop & Revert) |
|---|---|---|---|
| **HTTP `5xx` rate** | `0%` (occasional single transient retry) | `> 0.5%` over 15 min | **`>= 2%`** over 10 min OR any recurring `500` on `/health`, login, or attendance save |
| **HTTP `4xx` spikes** | Steady baseline | Sudden `> 3x` spike in `401`/`403` (could mean CSRF origin mismatch or cookie `Secure` flag issue) | Legitimate users blocked from logging in or saving attendance (`> 10%` of requests returning `401`/`403`) |
| **Login failures** | `< 5%` of attempts | `5%–15%` (check `SECRET_KEY`, cookie domain, `CSRF_TRUSTED_ORIGINS`) | **`> 15%`** of valid logins failing or users logged out immediately after refresh |
| **Slow endpoints** | Dashboards `< 1.5 s`, login `< 1.0 s`, exports `< 4.0 s` | Dashboards `> 2.0 s` or exports `> 6.0 s` | Sustained **`> 5.0 s`** timeouts (`504`/`408`) across portals |
| **Attendance submit errors** | `0` failed valid submissions | Any `400`/`422`/`409` spike on valid faculty/HOD saves | **Any data loss, wrong-class write, duplicate row, or `5xx` on attendance submit** |
| **Push notification failures** | Expected `NO_TOKENS` for devices without FCM token; `0` auth/cert crashes | `> 5%` delivery errors on active tokens | Invalid Firebase credential crash blocking attendance save or app startup |
| **Face recognition / Batch Photos** | `0` wrong-student matches | High unrecognised rate (check lighting/photo resolution) | **Even 1 confirmed wrong-student identity match** (disable batch auto-match, switch to manual mode immediately) |

### Extra Checks (First 48 Hours)
- **Hours 0–2:** Confirm `/health` returns `200`, Admin login/refresh/logout works in browser with **zero console CSP errors**, and one test attendance record matches identically across Faculty, HOD, Principal, Admin, and Student portals.
- **Hours 2–12:** Check container restart count (should be `0`), database connection pool usage, and disk space.
- **Hours 12–48:** Re-run `scripts/post_deploy_check.py`, verify automated daily database backups completed, and review aggregate `4xx`/`5xx`/traceback counts.

---

## 3. Exact Rollback Procedure

### A. Roll Back the Code Merge (Git)

Find the merge commit hash that merged `audit/fix-v2.2.21` into your main branch:

```powershell
git log --oneline --merges -n 5
```

Revert the merge commit safely (keeping Git history intact, using mainline parent `1`):

```powershell
git revert -m 1 <MERGE_COMMIT_HASH> --no-edit
# Re-run smoke tests before redeploying:
python scripts/smoke_test.py
# Then redeploy the reverted commit through your normal Catalyst pipeline.
```

*(Never run `git push --force` on your main branch.)*

### B. Restore the SQLite Backup (If Rolling Back Before Full PostgreSQL Cutover)

1. **Stop the app server** so no writes occur during restore.
2. **Preserve the current DB file** for forensic inspection (do not delete it immediately):
   ```powershell
   Copy-Item E:\originalam\attendance_system.db E:\originalam\backups\attendance_system.pre_rollback.db
   ```
3. **Verify your pre-deploy backup's SHA-256 hash** matches the hash recorded during Step 2 of `LAUNCH_RUNBOOK.md`:
   ```powershell
   Get-FileHash E:\originalam\backups\<PRE_DEPLOY_BACKUP>.db -Algorithm SHA256
   ```
4. **Restore the verified backup** (and remove stale `-wal` / `-shm` sidecar files if present):
   ```powershell
   Remove-Item E:\originalam\attendance_system.db-wal, E:\originalam\attendance_system.db-shm -ErrorAction SilentlyContinue
   Copy-Item E:\originalam\backups\<PRE_DEPLOY_BACKUP>.db E:\originalam\attendance_system.db -Force
   ```
5. **Verify integrity & row counts** before restarting:
   ```powershell
   python -c "import sqlite3; c=sqlite3.connect(r'E:\originalam\attendance_system.db'); print(c.execute('PRAGMA integrity_check;').fetchone()); print('students=', c.execute('SELECT COUNT(*) FROM students;').fetchone()[0], 'attendance=', c.execute('SELECT COUNT(*) FROM attendance;').fetchone()[0])"
   ```
6. **Restart the server** and run `python scripts/post_deploy_check.py`.

### C. Roll Back PostgreSQL Cutover

If you already switched `DATABASE_URL` to PostgreSQL and need to revert to the pre-cutover snapshot:
1. Follow `docs/POSTGRES_MIGRATION_AND_ROLLBACK.md` to pause writes and switch `DATABASE_URL` back to the verified backup target (or restore the pre-cutover `pg_dump` snapshot).
2. Re-run `python scripts/post_deploy_check.py` and confirm attendance counts match.

---

## 4. Post-Incident Notes

After any rollback:
- Capture the timestamp, failing endpoint(s), and aggregate error counts (**never paste tokens, cookies, passwords, or student names/phones into tickets or chat**).
- Re-verify in staging before attempting a second deploy.
