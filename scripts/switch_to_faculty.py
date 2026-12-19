import sys
import os
import json
import subprocess

sys.path.insert(0, os.path.abspath('.'))

from app.core.database import SessionLocal
from app.models.user import User, Faculty
from app.core.security import create_access_token

db = SessionLocal()
u = db.query(User).filter(User.username == 'fac02').first()
f = db.query(Faculty).filter(Faculty.user_id == u.id).first()

token = create_access_token(subject=str(u.id), role=u.role.value if hasattr(u.role, 'value') else str(u.role))

cached_user = {
    "id": u.id,
    "username": u.username,
    "email": u.email,
    "role": "FACULTY",
    "is_active": True,
    "full_name": f.full_name if f else "Faculty Member",
    "faculty_profile_id": f.id if f else None,
    "force_password_change": False,
    "is_class_advisor": True,
    "advised_class_id": 5,
    "advised_class_name": "III Year CSE Cyber Security - Class 2",
    "department": f.department if f else "CSE Cyber Security",
    "employee_id": f.employee_id if f else "FAC02",
    "avatar_id": f.avatar_id if f and f.avatar_id else "faculty_female_01",
    "phone": f.phone if f else "+91 9442883000",
    "institution": "Main Campus",
    "created_at": "2026-09-27T12:00:00"
}
user_json = json.dumps(cached_user).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

xml_content = f"""<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <string name="flutter.pref_custom_backend_url">https://quoted-refinance-thehun-remark.trycloudflare.com</string>
    <string name="flutter.pref_backup_auth_token">{token}</string>
    <string name="flutter.pref_cached_user">{user_json}</string>
    <boolean name="flutter.pref_keep_me_signed_in" value="true" />
    <string name="flutter.pref_theme_mode">light</string>
</map>"""

db.close()

# Write to temp file
temp_path = "scripts/temp_faculty_prefs.xml"
with open(temp_path, "w", encoding="utf-8") as file:
    file.write(xml_content.strip())

# Copy to device via run-as
p = subprocess.Popen(['adb', '-s', 'RZCY935CVJF', 'shell', 'run-as', 'com.aifaceattendance.mobile_app', 'sh', '-c', 'cat > shared_prefs/FlutterSharedPreferences.xml'], stdin=subprocess.PIPE, text=True)
p.communicate(input=xml_content.strip())
print(f"Faculty preferences written (exit code: {p.returncode})")

# Stop and restart app
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'am', 'force-stop', 'com.aifaceattendance.mobile_app'], check=True)
time.sleep(1)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'am', 'start', '-n', 'com.aifaceattendance.mobile_app/.MainActivity'], check=True)
print("Restarted app as Faculty. Waiting 5s for dashboard to load...")
time.sleep(5)

# Screenshot
evidence_png = r"E:\originalam\reports\go-On_Visual_Regression_Evidence\mobile_faculty_dashboard_live.png"
subprocess.run(f'adb -s RZCY935CVJF exec-out screencap -p > "{evidence_png}"', shell=True, check=True)
print(f"Captured screen to {evidence_png}")
