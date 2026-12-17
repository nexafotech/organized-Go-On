from pathlib import Path

p = Path("app/services/app_update_service.py")
content = p.read_text(encoding="utf-8")

methods_to_insert = '''    @classmethod
    def find_release_file(cls, release: AppRelease) -> Optional[str]:
        """
        Resolves the physical storage file path or remote CDN URL for an AppRelease.
        Searches all known candidate directories: data/apk_releases, dist, app/static/releases,
        and recognizes remote http/https URLs.
        """
        if not release:
            return None

        # 1. If release file_path is already a remote URL (e.g. GitHub Release, S3, Cloudflare CDN)
        if release.file_path and (release.file_path.startswith("http://") or release.file_path.startswith("https://")):
            return release.file_path

        # 2. Local filesystem candidate search
        clean_v = re.sub(r"[^\\w\\.-]", "_", release.version_name) if release.version_name else ""
        candidates = [
            release.file_path,
            os.path.join(RELEASES_DIR, release.file_name) if release.file_name else None,
            os.path.join(BASE_DIR, "data", "apk_releases", release.file_name) if release.file_name else None,
            os.path.join(BASE_DIR, "dist", release.file_name) if release.file_name else None,
            os.path.join(BASE_DIR, "dist", f"go-on-v{clean_v}.apk") if clean_v else None,
            os.path.join(BASE_DIR, "dist", f"go-On-v{clean_v}-code{release.version_code}.apk") if clean_v else None,
            os.path.join(BASE_DIR, "dist", "go-on-v2.2.4.apk"),
            os.path.join(BASE_DIR, "dist", "go-On-latest.apk"),
            os.path.join(BASE_DIR, "app", "static", "releases", release.file_name) if release.file_name else None,
        ]

        for path in candidates:
            if path and os.path.isfile(path) and os.path.getsize(path) > 0:
                return path

        return None

    @classmethod
    def is_release_artifact_available(cls, release: AppRelease) -> bool:
        """Returns True if the binary artifact for the release is accessible on server storage or remote CDN."""
        return cls.find_release_file(release) is not None

    @classmethod
    def check_update('''

check_update_signature = '    @classmethod\n    def check_update('

if check_update_signature in content:
    content = content.replace(check_update_signature, methods_to_insert, 1)

guard_target = '''        # Check if mandatory: either explicitly marked mandatory or client is below min supported version
        is_mandatory = active.is_mandatory or (client_version_code < active.min_supported_version_code)

        return {'''

guard_replacement = '''        # Check if mandatory: either explicitly marked mandatory or client is below min supported version
        is_mandatory = active.is_mandatory or (client_version_code < active.min_supported_version_code)

        # CRITICAL UPDATE INTEGRITY GUARD:
        # Never advertise an update if the downloadable artifact is missing from server storage!
        # If the file is missing, advertising it causes clients to fail with HTTP 404.
        if not cls.is_release_artifact_available(active):
            logger.warning(
                "[APP UPDATE GUARD] Active release v%s (code %d) found in DB, but artifact is missing on server storage. "
                "Suppressing update_available to prevent client HTTP 404 download failures.",
                active.version_name,
                active.version_code,
            )
            return {
                "update_available": False,
                "current_version_code": client_version_code,
                "latest_version_code": client_version_code,
                "latest_version_name": client_version_name or active.version_name,
                "package_name": active.package_name or EXPECTED_PACKAGE_NAME,
                "message": "Your app is up to date.",
            }

        return {'''

if guard_target in content:
    content = content.replace(guard_target, guard_replacement, 1)
    p.write_text(content, encoding="utf-8")
    print("APP_UPDATE_SERVICE_PATCHED_LF")
else:
    guard_target_crlf = guard_target.replace("\n", "\r\n")
    guard_replacement_crlf = guard_replacement.replace("\n", "\r\n")
    if guard_target_crlf in content:
        content = content.replace(guard_target_crlf, guard_replacement_crlf, 1)
        p.write_text(content, encoding="utf-8")
        print("APP_UPDATE_SERVICE_PATCHED_CRLF")
    else:
        print("ERROR: guard_target not found")
