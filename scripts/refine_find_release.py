from pathlib import Path

p = Path("app/services/app_update_service.py")
content = p.read_text(encoding="utf-8")

old_find = """        clean_v = re.sub(r"[^\\w\\.-]", "_", release.version_name) if release.version_name else ""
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
        ]"""

new_find = """        clean_v = re.sub(r"[^\\w\\.-]", "_", release.version_name) if release.version_name else ""
        candidates = [
            release.file_path,
            os.path.join(RELEASES_DIR, release.file_name) if release.file_name else None,
            os.path.join(BASE_DIR, "data", "apk_releases", release.file_name) if release.file_name else None,
            os.path.join(BASE_DIR, "dist", release.file_name) if release.file_name else None,
            os.path.join(BASE_DIR, "dist", f"go-on-v{clean_v}.apk") if clean_v else None,
            os.path.join(BASE_DIR, "dist", f"go-On-v{clean_v}-code{release.version_code}.apk") if clean_v else None,
            os.path.join(BASE_DIR, "app", "static", "releases", release.file_name) if release.file_name else None,
        ]
        # Only allow latest.apk or version-pinned fallback if version matches exactly
        if clean_v == "2.2.4" or getattr(release, 'version_code', 0) == 24:
            candidates.append(os.path.join(BASE_DIR, "dist", "go-on-v2.2.4.apk"))
            candidates.append(os.path.join(BASE_DIR, "dist", "go-On-latest.apk"))"""

if old_find in content:
    content = content.replace(old_find, new_find, 1)
    p.write_text(content, encoding="utf-8")
    print("FIND_RELEASE_FILE_REFINED_LF")
else:
    old_crlf = old_find.replace("\n", "\r\n")
    new_crlf = new_find.replace("\n", "\r\n")
    if old_crlf in content:
        content = content.replace(old_crlf, new_crlf, 1)
        p.write_text(content, encoding="utf-8")
        print("FIND_RELEASE_FILE_REFINED_CRLF")
    else:
        print("ERROR: old_find not found")
