import subprocess
import os

xml_content = """<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <string name="flutter.pref_custom_backend_url">https://quoted-refinance-thehun-remark.trycloudflare.com</string>
    <string name="flutter.pref_backup_auth_token">eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE3OTM0NzA4NTAsInN1YiI6IjU3Iiwicm9sZSI6IlNUVURFTlQiLCJpYXQiOjE3OTI4NjYwNTB9.NtQ5QZxWck84L_sW2P5o1XNJqxi77XXM7L0n9Um1tA4</string>
    <string name="flutter.pref_cached_user">{&quot;id&quot;:57,&quot;username&quot;:&quot;721025149046&quot;,&quot;email&quot;:&quot;rethishsugu28@gmail.com&quot;,&quot;role&quot;:&quot;STUDENT&quot;,&quot;is_active&quot;:true,&quot;full_name&quot;:&quot;RETHISH S&quot;,&quot;faculty_profile_id&quot;:null,&quot;force_password_change&quot;:false,&quot;is_class_advisor&quot;:false,&quot;advised_class_id&quot;:null,&quot;advised_class_name&quot;:null,&quot;department&quot;:null,&quot;employee_id&quot;:null,&quot;avatar_id&quot;:&quot;avatar_m4&quot;,&quot;phone&quot;:&quot;+91 9442883003&quot;,&quot;institution&quot;:&quot;Main Campus&quot;,&quot;created_at&quot;:&quot;2026-09-27T12:22:10.299637&quot;}</string>
    <boolean name="flutter.pref_keep_me_signed_in" value="true" />
    <string name="flutter.pref_displayed_notif_ids">VGhpcyBpcyB0aGUgcHJlZml4IGZvciBhIGxpc3Qu![&quot;646185614&quot;,&quot;237199&quot;,&quot;237264&quot;,&quot;237265&quot;]</string>
    <long name="flutter.goon_last_installed_version_code" value="22" />
    <string name="flutter.pref_theme_mode">light</string>
</map>"""

temp_file = 'scripts/temp_prefs.xml'
with open(temp_file, 'w', encoding='utf-8') as f:
    f.write(xml_content.strip())

# Backup original prefs first!
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'run-as com.aifaceattendance.mobile_app cp shared_prefs/FlutterSharedPreferences.xml /sdcard/FlutterSharedPreferences.xml.bak'], check=True)
print("Original preferences backed up to /sdcard/FlutterSharedPreferences.xml.bak")

# Push new prefs to /sdcard/ and copy into app data
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'push', temp_file, '/sdcard/temp_prefs.xml'], check=True)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'run-as com.aifaceattendance.mobile_app cp /sdcard/temp_prefs.xml shared_prefs/FlutterSharedPreferences.xml'], check=True)
print("Updated FlutterSharedPreferences.xml successfully")

# Verify
res = subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'run-as com.aifaceattendance.mobile_app cat shared_prefs/FlutterSharedPreferences.xml'], capture_output=True, text=True)
print("Updated file contents:")
print(res.stdout)
