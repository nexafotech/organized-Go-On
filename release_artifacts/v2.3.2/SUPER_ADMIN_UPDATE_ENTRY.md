# Super Admin App Updates Form Entry (`v2.3.2+44`)

Use **Super Admin Console → App Updates** (`#tab-app-updates` in [app/templates/admin_panel.html](../../app/templates/admin_panel.html)) or the backend endpoints in [app/api/admin_app_updates.py](../../app/api/admin_app_updates.py) after building the signed production APK with real pins and your permanent release keystore.

> **OWNER ACTION:** **Signed APK not built.** `sha256_checksum`, `file_size_bytes`, and hosted URL values below MUST be populated from the real signed `app-release.apk` output printed by `./scripts/build_release_apk.sh`. Never publish a debug or throwaway APK.

---

## 1. Exact Model / API Field Values (`AppRelease` / `PublishReleaseRequest` / `RegisterRemoteReleaseRequest`)

| Backend Field (`app_releases` / API) | UI Control / Source | Exact Value for `v2.3.2` |
|---|---|---|
| `platform` | Hidden / JSON field | `"android"` |
| `package_name` | Parsed automatically from signed APK | `"com.aifaceattendance.mobile_app"` |
| `version_name` | Parsed from APK (`pubspec.yaml` `2.3.2+44`) | `"2.3.2"` |
| `version_code` | Parsed from APK (`pubspec.yaml` `2.3.2+44`) | `44` |
| `min_supported_version_code` | API `PublishReleaseRequest` / `RegisterRemoteReleaseRequest` | `1` *(unchanged conservative first-publish setting; raise only after verifying smooth rollout)* |
| `min_sdk_version` | Parsed from APK (`RegisterRemoteReleaseRequest` default `24`) | `24` *(column default `21`)* |
| `target_sdk_version` | Parsed from APK (`RegisterRemoteReleaseRequest` default `36`) | `36` *(column default `34`)* |
| `is_mandatory` | UI Checkbox `#apkIsMandatory` | `false` *(required for initial staged rollout / first publish)* |
| `send_notifications` | UI Checkbox `#apkSendNotifications` | `false` *(disable broadcast push on initial upload until live verification completes)* |
| `file_name` | Uploaded APK filename (`RegisterRemoteReleaseRequest` optional) | `"go-on-v2.3.2.apk"` *(or `"app-release.apk"`)* |
| `file_size_bytes` | Exact byte count of signed APK (`wc -c < app-release.apk`) | `FILL_AFTER_APK_BUILD (exact byte size from built signed app-release.apk)` |
| `sha256_checksum` | Lowercase 64-char hex digest (`sha256sum app-release.apk`) | `FILL_AFTER_APK_BUILD (64-char lowercase sha256sum of signed app-release.apk)` |
| `download_url` | Generated automatically on server publish as `/api/v1/app-updates/download/id/{id}` (or direct HTTPS URL if calling `/register-remote`) | `FILL_AFTER_APK_BUILD (auto-generated /api/v1/app-updates/download/id/{id} or direct HTTPS URL)` |

---

## 2. Exact Release Notes Text (`release_notes` / `#apkReleaseNotes`)

```text
• Go-On Android v2.3.2 (Build 44) — Security & Reliability Update
• Hardened sign-in response consistency and SPKI certificate pinning on production API connections
• Consistent app version reporting across mobile and web portals
• Background stability, backup verification, and performance improvements
```
