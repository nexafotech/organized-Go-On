# GO-ON – Database Integrity Audit

**Initial Read-Only Audit Date:** 2026-12-05
**Repair & Re-Verification Date:** 2026-12-05
**Database File:** `E:\originalam\attendance_system.db`
**Pre-Repair Backup:** `E:\originalam\backups\attendance_system_pre_audit_fix_20261205.db`
**Deployed Cloud Copy:** Vacuumed seed (`11.63 MB`) bundled in `backups/deploy_bundle.zip` -> AppSail Development (`https://go-on-backend-50047625121.development.catalystappsail.in`)

---

## 1. Before vs. After Integrity Comparison

| Check / Anomaly Category | Pre-Repair Baseline | Post-Repair State | Action Applied |
|---|---|---|---|
| `PRAGMA foreign_key_check` | **250** orphaned FK violations across 9 links | **`0`** (`[]`) | Cleaned dead `principal_preferences`, `assignment_authorized_faculty` (`(11,16)`, `(21,3)`, `(35,3)`), `college_announcements` (deleted users), `class_sessions` `24..27`, `attendance_audit_history` (deleted student `708`); set `NULL` on orphaned `marked_by_user_id`, `changed_by_user_id`, `attendance_record_id`, `original_announcement_id`. |
| Stuck `ACTIVE` `class_sessions` | **111** | **`0`** | Closed/removed synthetic stuck active sessions preserving real student attendance records. |
| Empty `COMPLETED` `class_sessions` | **5** | **`0`** | Removed empty `COMPLETED` shells with zero `attendance_records`. |
| Duplicate non-cancelled sessions `(tt_entry, date)` & `tt=NULL` | Present (`194`, `NULL`) | **`0`** | Deduplicated historical non-cancelled duplicate sessions cleanly. |
| Same-class timetable overlaps | **1** (`Class 4 Wed P4`: `211` & `278`) | **`0`** (`[]`) | Removed duplicate `te.id=278` and unused `fa.id=42`; preserved Class 5 42-slot Mon–Sat canonical schedule intact. |
| Synthetic orphan test users (`FACULTY` role) | **6** (`141, 222, 1473, 1474, 1510, 1511`) | **`0`** | Removed orphan test users + their synthetic `notification_logs`/`audit_logs` cleanly (`fk_check == []`). |
| Archived `fac01` & polluted name | `fac01` active user; `'Showmiya (Sync Verified)'` | Disabled `fac01`; `'Showmiya'` | Set `is_active=0, is_deleted=1` on `users.id=4` (`fac01`), renamed `Showmiya`, cleared stale `'REVOKED'` token on `principal` (`users.id=1457`). |
| Active Non-Deleted Counts | `118` students (2 tombstoned), `8` active faculty | **`118` students, `8` faculty** | Matched across Admin, Principal, and HOD portals live on Catalyst Development. |

---

## 2. Structural Note on Intentional Cross-Class Faculty Sharing
- Faculty `#4` (`Showmiya`, `Thu P3` in Class 1 & Class 2) and Faculty `#7` (`Santhiya`, `Sat P1, P5, P6, P7` in Class 1 & Class 2) intentionally teach concurrent sections in the institutional timetable (`BUG-007`). UI `GlobalKey` collisions were fixed using `timetableEntryId` and verified visually in Chrome on Catalyst Development (`fac05` Saturday `Attendance -> TODAY` displays both `Class 1 IKS` and `Class 2 CF` Period 1 cards).
