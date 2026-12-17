# GO-ON – Cross-Panel Data Synchronization Audit

**Status:** Phase Ten Code & Live Audit Complete (Inconsistencies Identified; Ready for Repair)

---

## 1. Sync Bus & Real-Time Polling Verification (`app/services/sync_bus.py`, `admin_app.js`, `sync_service.dart`)
- Backend `SyncBus` maintains monotonic `global_version`, `boot_id`, 15 entity versions, and a 500-event ring buffer (`get_status`, SSE `/sync/stream`).
- **Limitation / Deployment Note**: `SyncBus` is in-memory per Python worker process; multi-worker deployments trigger `boot_id` mismatch which Flutter `SyncService` (`sync_service.dart:214-228`) & `AdminSyncManager` (`admin_app.js:294`) detect and compensate by calling `_refreshActiveRoleSnapshot()` / `refreshCurrentTab()`.
- All `/api/*` endpoints return `Cache-Control: no-store` / reload persistence in Flutter Web succeeded for all 5 roles on live Catalyst Dev (`task-60733`).

## 2. Observed Cross-Panel Data Discrepancies (Why Panels Diverged)
1. **Student & Faculty Count Mismatch (`BUG-010`)**:
   - Principal Portal & HOD Portal: `118` Active Students (`is_deleted == False`), `10` Active Faculty (`2` soft-deleted students excluded).
   - Super Admin Biometrics (`admin_enrollment.py` & Flutter `AdminStudentFaceScreen`): `120` Total Students (`35` Enrolled, `85` Pending).
   - Super Admin Class Advisors (`admin.py:1388-1435`): `Class 1 = 65` (vs Class Advisor Roster `63`!), `Class 2 = 55`, `11` Eligible Faculty (vs `10`).
   - Faculty `available-periods` (`yesterday_periods`): leaks soft-deleted `'Prof. Tested Faculty (Archived)'` alongside `'Showmiya (Sync Verified)'`.
2. **Overall Attendance Rate Mismatch (`BUG-013`)**:
   - Super Admin `/dashboard-stats`: `81.0%` vs Principal `/departments`: `80.8%` (`principal.py:335-340` omits `SessionStatus.CANCELLED` filter and deduplication).
3. **Notification Delivery & Foreground Sync (`BUG-006`)**:
   - Web Push successes recorded as `FAILED` in `NotificationLog` (`fcm_service.py:2576` missing `"success": True`).
   - Attendance record updates that reuse `existing_log` (`notification_service.py:1018`) keep the same `NotificationLog.id`, causing Flutter `pollInAppNow` (`notification_service.dart:1878-1885`) to skip showing a notification popup for modified attendance!
   - When Web `Notification.permission != 'granted'`, `_pollNotifications` and `SyncService` `support_tickets` omit in-app banner fallback (`NotificationToast.showInAppMessagePopup`), leaving Web users with zero visible notification alerts.
4. **Faculty Double-Booking vs Timetable Visibility (`BUG-007`)**:
   - HOD `Today's Absentees` shows `Santhiya` assigned to `P1` in BOTH `Class 1` (`229`) and `Class 2` (`271`), while Faculty `Attendance -> TODAY` drops `Class 1` (`229`) due to duplicate `GlobalKey(periodNumber)` in `faculty_attendance_screen.dart:642`.
