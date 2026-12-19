# GO-ON Department Pilot Checklist (1–2 Weeks, Single Department)

Use this checklist alongside `scripts/pilot_daily_report.py` and `FIRST_48_HOURS.md` during the controlled single-department pilot before expanding to other departments.

---

## 1. Daily Checks — Faculty
- [ ] Mark attendance for scheduled periods without page freezes or blank/infinite spinners.
- [ ] Verify unmarked students stay `UNMARKED` after batch photo matching until you explicitly confirm remaining as `ABSENT` or set `OD`.
- [ ] Confirm saved attendance counts remain identical immediately after refreshing or reopening the session.
- [ ] Note any photo where a wrong student was suggested — **stop auto-match immediately**, switch to manual, and log the `photo_id` (no names).
- [ ] Report any error toast, timeout, or confusing button label with the screen name and approximate time.

## 2. Daily Checks — HOD
- [ ] Confirm `Overview` totals (Present / Absent / On-Duty / Pending) match submitted classes in `My Teaching` and `Timetable`.
- [ ] Spot-check at least `1` class on both web browser and Android phone for cross-panel sync parity.
- [ ] Review substitute assignments and confirm student list filters/search behave cleanly.
- [ ] Run the aggregate daily report (zero names/tokens printed):
  ```powershell
  $env:GOON_PILOT_DATABASE_URL = "<READ_ONLY_OR_PROD_DB_URL>"
  python scripts/pilot_daily_report.py --department "<DEPT>" --start-date YYYY-MM-DD --end-date YYYY-MM-DD --log-file "<LOG_PATH>"
  ```
- [ ] Confirm `sessions_with_zero_marks` is explained (e.g., holiday/cancelled class) and investigate any unexpected `http_5xx` or spike in `overrides_after_submission`.

## 3. End-of-Pilot Feedback Questions (Anonymous / ID-Free)
1. How fast did attendance marking feel compared to your previous process? (Faster / Same / Slower)
2. Did you encounter any session that failed to load, hung on a spinner, or lost saved marks? (Yes/No + screen)
3. Was the batch photo review + "Mark All Remaining as Absent" workflow clear and easy to override? (1–5)
4. On mobile (portrait and landscape), were all student rows and the Submit button easy to reach? (1–5)
5. Did students or faculty report any login issues, unexpected logouts, or missing attendance updates? (Yes/No + time)
6. What is the single biggest improvement needed before expanding to the next department?

## 4. Go / No-Go Criteria for Expanding to Other Departments

| Criterion | GO (Expand) | NO-GO (Hold & Fix) |
|---|---|---|
| **Wrong-identity face matches** | **`0`** confirmed false accepts across entire pilot | **`>= 1`** confirmed false accept |
| **Attendance data loss / cross-class write** | **`0`** incidents | **`>= 1`** incident |
| **HTTP `5xx` error rate** | `< 0.5%` (target `0%`) | `>= 2%` or recurring `500` on login / submit |
| **Cross-panel parity (Faculty/HOD/Principal/Student)** | `100%` match on daily spot checks | Any unexplained discrepancy |
| **Login & session reliability** | No widespread `401`/CSRF/logout reports | Users locked out or logged out on refresh |
| **Owner prerequisites complete** | `SEC-001..003`, managed PostgreSQL, official release keystore, backup verified | Any P0 owner item still incomplete |
| **Faculty usability score** | Average `>= 4/5`, majority willing to recommend | Critical workflow blocker reported |
