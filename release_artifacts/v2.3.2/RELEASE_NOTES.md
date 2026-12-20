# GO-ON Release Notes — `v2.3.2` (Build `44`)

Release `v2.3.2+44` is a security, reliability, and operational readiness update built on top of `v2.3.1-final7`.

## Security Enhancements
- **Stronger sign-in protection:** Equalized login and identifier-validation response times (`auth/login`, `auth/student/login`, `auth/validate-identifier`) and unified error responses so attackers cannot guess valid usernames by timing or error codes. Existing 6-attempt lockout protections remain active.
- **Mobile server identity pinning (SPKI):** Production Android and iOS builds verify the server's cryptographic public-key fingerprint (`GOON_SPKI_PINS`) before transmitting credentials or attendance data. Connections fail safely if the server key does not match, without falling back to unverified connections.
- **HTTPS-only iOS transport policy:** Replaced permissive ATS settings in `mobile/ios/Runner/Info.plist` with strict HTTPS-only transport rules (`NSAllowsArbitraryLoads = false`).
- **Pre-commit secret protection:** Added automated checks to stop API keys, private keys, or credentials from entering the repository.

## Operations, Backup & Rollout Readiness
- **Verified database backup & restore:** Added checksum verification and remote-target safety interlocks (`scripts/restore_db.sh` with `--allow-remote-nonprod` and `--i-know-this-is-prod`) and verified clean dump/restore at institutional scale (`5,000` students, `4,000` sessions, `200,000` attendance records).
- **Live health monitoring & rollback plan:** Added `scripts/post_launch_watch.py` and the 72-hour monitoring and rollback runbook covering login errors, server errors, face-match false rejects, lockouts, notification delivery, and certificate expiry.
- **Consistent versioning & clean automated suite:** Unified version reporting (`2.3.2+44`) across mobile, backend, and web metadata and converted all previously live-port tests into isolated in-process tests with `0` failures.

## Platform Scope Note
- **Pilot platform:** Initial rollout targets **Android** (`com.aifaceattendance.mobile_app`). An iOS build was **not** compiled or tested because macOS/Xcode hardware and Apple signing credentials are not available in this build environment.
