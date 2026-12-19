with open(r"app/services/admin_export_service.py", "rb") as f:
    content = f.read()

target = b"from app.services.report_branding import BRAND_NAME, badge_path"
replacement = b"from app.services.report_branding import BRAND_NAME, badge_path\r\nfrom app.engines.attendance_engine import resolve_attendance_marker"

if target in content:
    content = content.replace(target, replacement, 1)
    with open(r"app/services/admin_export_service.py", "wb") as f:
        f.write(content)
    print("Successfully patched admin_export_service.py")
else:
    print("Target not found")
