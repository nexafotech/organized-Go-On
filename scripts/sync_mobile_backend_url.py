import subprocess
import os
import sys
from html import escape as _xml_escape

token = os.getenv("GOON_TEST_TOKEN", "").strip()
if not token:
    sys.exit("[ERROR] Missing GOON_TEST_TOKEN environment variable.")
cached_user_json = os.getenv("GOON_CACHED_USER_JSON", "{}")

xml_content = f"""<?xml version='1.0' encoding='utf-8' standalone='yes' ?>
<map>
    <string name="flutter.pref_custom_backend_url">https://quoted-refinance-thehun-remark.trycloudflare.com</string>
    <string name="flutter.pref_backup_auth_token">{_xml_escape(token)}</string>
    <string name="flutter.pref_cached_user">{_xml_escape(cached_user_json)}</string>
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
