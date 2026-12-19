from pathlib import Path

p = Path("app/api/app_updates.py")
content = p.read_text(encoding="utf-8")

old_stream_code = """    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    candidates = [
        release.file_path,
        os.path.join(base_dir, "data", "apk_releases", release.file_name) if release.file_name else None,
        os.path.join(base_dir, "dist", release.file_name) if release.file_name else None,
        os.path.join(base_dir, "dist", "go-on-v2.2.4.apk"),
        os.path.join(base_dir, "dist", "go-On-latest.apk"),
    ]
    file_path = None
    for c in candidates:
        if c and os.path.isfile(c):
            file_path = c
            break

    if not file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"APK binary for release v{getattr(release, 'version_name', 'unknown')} not found on server storage.",
        )
    file_size = os.path.getsize(file_path)
    file_name = release.file_name"""

new_stream_code = """    file_path = AppUpdateService.find_release_file(release)
    if not file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"APK binary for release v{getattr(release, 'version_name', 'unknown')} not found on server storage.",
        )

    # Remote URL / Cloud CDN redirect support (e.g. GitHub Releases, S3, Cloudflare CDN)
    if file_path.startswith("http://") or file_path.startswith("https://"):
        AppUpdateService.increment_download_count(db, release.id)
        from fastapi.responses import RedirectResponse
        return RedirectResponse(
            url=file_path,
            status_code=status.HTTP_307_TEMPORARY_REDIRECT,
        )

    file_size = os.path.getsize(file_path)
    file_name = release.file_name or os.path.basename(file_path)"""

if old_stream_code in content:
    content = content.replace(old_stream_code, new_stream_code, 1)
    p.write_text(content, encoding="utf-8")
    print("APP_UPDATES_PATCHED_LF")
else:
    old_crlf = old_stream_code.replace("\n", "\r\n")
    new_crlf = new_stream_code.replace("\n", "\r\n")
    if old_crlf in content:
        content = content.replace(old_crlf, new_crlf, 1)
        p.write_text(content, encoding="utf-8")
        print("APP_UPDATES_PATCHED_CRLF")
    else:
        print("ERROR: old_stream_code not found")
