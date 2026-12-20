# GO-ON Notification Count, Unread Policy & Sync Specification (`WP1`)

## 1. Authoritative Counting Policy

Every badge, inbox header, filter pill, dashboard metric, and API response across **Super Admin Web Console (`/admin`)** and **Flutter Web / Mobile Portals (`Principal`, `HOD`, `Faculty`, `Student`, `Admin`)** MUST conform to one strict set of invariants:

- **Ownership Scope:** Strictly `NotificationLog.user_id == current_user.id` derived solely from the authenticated session (JWT Bearer token or HttpOnly session cookie). Endpoints NEVER accept a client-supplied user ID to read or mutate another user's counts.
- **Active Scope (`is_deleted`):** Only non-deleted rows qualify: `is_deleted == False OR is_deleted IS NULL`. Soft-deleted rows (`is_deleted == True`) NEVER contribute to `total_count`, `unread_count`, or `read_count`.
- **`TOTAL` (`total_count`):** Count of active `NotificationLog` rows belonging to `current_user.id`.
- **`UNREAD` (`unread_count`):** Subset of active rows where **`is_read == False OR is_read IS NULL`** (`NULL` is defensively treated as unread so partial/legacy rows never drop off user badges).
- **`READ` (`read_count`):** Subset of active rows where `is_read == True` (`read_count == total_count - unread_count`).
- **Hard Invariants:**
  - `0 <= unread_count <= total_count`
  - `read_count + unread_count == total_count`
  - **No double counting:** Each `NotificationLog` row is counted once regardless of category or delivery channel.
  - **No cross-entity mixing:** `SupportTicket` / `TicketMessage` unread counts MUST NOT be added into notification badges or `/notifications/unread-count`. Support tickets retain their own independent sidebar badge (`#unreadTicketsBadge`). `AttendanceRecord` rows MUST NOT be mixed into notification counts.
  - **No client truncation:** Badges and header totals MUST NEVER be calculated by counting a truncated client list slice (`limit=20`, `limit=30`, `limit=50`, or `limit=100`). Pagination affects only the rendered list window, never `total_count` or `unread_count`.

### Category Inclusion (`NotificationLog.notification_type`)
All user-facing notification categories persisted in `notification_logs` follow the same counting policy:
- **`ADMIN` / `GENERAL` / `SYSTEM`:** Administrative broadcasts, college-wide announcements, and system notices targeted to the user.
- **`ATTENDANCE`:** Attendance marking / status-change alerts addressed to the authenticated recipient.
- **`NEXT_CLASS_STUDENT` / `NEXT_CLASS_FACULTY`:** Automated pre-class timetable reminders addressed to the authenticated recipient.
- **`ACCOUNT`:** Security / password / account-level alerts addressed to the user.

---

## 2. Read-Only Development Database Audit Findings

Inspected read-only against hot-backup snapshot `goon_sqlite_20261220T223706Z.db` (SHA-256 `c24238b701cb24e89270678a53cfe88bd7dc34bc172cdf6a66acd3de81fb5ba5`). Original `attendance_system.db` was never modified and no notification rows were deleted.

| Audit Check | Observed Count | Notes |
|---|---:|---|
| `notification_logs` total rows | `13,751` | Active + soft-deleted across all users |
| `is_read IS NULL` | `0` | Schema enforces `BOOLEAN NOT NULL DEFAULT 0`; defensive `IS NULL` fallback kept in queries |
| `is_deleted IS NULL` / `is_pinned IS NULL` | `0` / `0` | Schema enforces `BOOLEAN NOT NULL DEFAULT 0` |
| `created_at IS NULL` | `0` | All timestamps populated |
| Orphan `user_id` (missing parent `users` row) | `0` | Foreign key integrity intact |
| Notifications tied to inactive/soft-deleted users | `52` | Inactive accounts cannot authenticate (`403`) |
| Duplicate tuples `(user_id, type, title, body, reference_date, timetable_entry_id)` on `is_deleted = 0` | `1,249` groups | Historical broadcast / reminder repeats; preserved untouched per non-destructive policy |
| Active notifications (`is_deleted = 0`) by role (`total / unread`) | Admin: `217 / 217`, Faculty: `455 / 455`, HOD: `71 / 69`, Principal: `34 / 34`, Student: `12,921 / 12,809` | Per-user totals frequently exceed `limit=30` and `limit=50`, explaining badge/list truncation bugs |
| `device_tokens` | `101` (`0` active, `101` inactive) | Android FCM tokens |
| `web_push_subscriptions` | `5` (`0` active, `5` inactive) | `android_web: 2`, `desktop_web: 1`, `ios_pwa: 1`, `web: 1` |
| `scheduled_notifications` | `80` | Historical/pending schedules |

---

## 3. Single Counting Service & Endpoint Contract

`NotificationService.get_user_notification_counts(db, user_id)` in [`app/services/notification_service.py`](../app/services/notification_service.py) executes one grouped SQL aggregate returning `{"unread_count": int, "total_count": int, "read_count": int}`:
- `GET /api/v1/notifications/unread-count` returns `{unread_count, total_count, read_count}`.
- `POST /api/v1/notifications/{id}/read`, `POST /api/v1/notifications/read-all`, `DELETE /api/v1/notifications/{id}`, `DELETE /api/v1/notifications/unpinned`, `DELETE /api/v1/notifications/read` attach fresh `{unread_count, total_count, read_count}`.
- `GET /api/v1/hod/dashboard`, `GET /api/v1/hod/notifications`, `POST /api/v1/hod/notifications/{id}/read`, `POST /api/v1/hod/notifications/read-all` delegate strictly to `NotificationService`.
- `GET /api/v1/principal/dashboard`, `GET /api/v1/principal/notifications`, `POST /api/v1/principal/notifications/{id}/read`, `POST /api/v1/principal/notifications/read-all` delegate strictly to `NotificationService`.

---

## 4. Client Reconciliation & Cross-Tab Sync

- **Single authoritative store (`NotificationService` on Flutter, `loadSupportTicketBadge`/`loadAdminNotificationCenter` on Admin Console):** Mutations reconcile immediately from backend response counts and `/api/v1/notifications/unread-count`.
- **Sequence guards:** Monotonic request sequence counters discard slower out-of-order responses so stale counts/lists never overwrite newer state.
- **Polling safety:** Background `pollInAppNow()` refreshes unread/total counts without truncating an already expanded loaded list down to 20 items.
- **Cross-tab sync (Web):** Uses `BroadcastChannel('goon_notifications_sync')` with a `localStorage` storage-event fallback (`goon_notif_sync_evt`) carrying `{event_type, user_key, ts}` so mark-read / read-all / delete / logout in Tab A reconciles Tab B immediately via backend `/unread-count` without cross-user leakage.
