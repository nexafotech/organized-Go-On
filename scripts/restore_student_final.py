import sys, os, subprocess, time, json
sys.path.insert(0, os.path.abspath('.'))
from app.core.database import SessionLocal
from app.models.user import User

db = SessionLocal()
u = db.query(User).filter(User.id == 57).first()
token = u.session_token

cached_user = {
    "id": 57,
    "username": "721025149046",
    "email": "rethishsugu28@gmail.com",
    "role": "STUDENT",
    "is_active": True,
    "full_name": "RETHISH S",
    "faculty_profile_id": None,
    "force_password_change": False,
    "is_class_advisor": False,
    "advised_class_id": None,
    "advised_class_name": None,
    "department": None,
    "employee_id": None,
    "avatar_id": "avatar_m4",
    "phone": "+91 9442883003",
    "institution": "Main Campus",
    "created_at": "2026-09-27T12:22:10.299637"
}
user_json = json.dumps(cached_user).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

xml_content = f"""<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <string name="flutter.pref_custom_backend_url">https://quoted-refinance-thehun-remark.trycloudflare.com</string>
    <string name="flutter.pref_backup_auth_token">{token}</string>
    <string name="flutter.pref_cached_user">{user_json}</string>
    <boolean name="flutter.pref_keep_me_signed_in" value="true" />
    <long name="flutter.goon_last_installed_version_code" value="22" />
    <string name="flutter.pref_theme_mode">light</string>
</map>"""
db.close()

with open("scripts/temp_restore_student.xml", "w", encoding="utf-8") as f:
    f.write(xml_content.strip())

subprocess.run(['adb', '-s', 'RZCY935CVJF', 'push', 'scripts/temp_restore_student.xml', '/data/local/tmp/student_prefs.xml'], check=True)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'chmod', '777', '/data/local/tmp/student_prefs.xml'], check=True)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'run-as', 'com.aifaceattendance.mobile_app', 'cp', '/data/local/tmp/student_prefs.xml', 'shared_prefs/FlutterSharedPreferences.xml'], check=True)

# Force stop and start app
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'am', 'force-stop', 'com.aifaceattendance.mobile_app'], check=True)
time.sleep(1)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'am', 'start', '-n', 'com.aifaceattendance.mobile_app/.MainActivity'], check=True)
print("Restarted app as Student.")
time.sleep(5)

evidence_png = r"E:\originalam\reports\go-On_Visual_Regression_Evidence\mobile_student_session_restored.png"
subprocess.run(f'adb -s RZCY935CVJF exec-out screencap -p > "{evidence_png}"', shell=True, check=True)
print("Captured restored screen")
