import subprocess
import os

# 1. Read existing prefs and save local backup
res = subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'run-as', 'com.aifaceattendance.mobile_app', 'cat', 'shared_prefs/FlutterSharedPreferences.xml'], capture_output=True, text=True)
backup_path = os.path.join('reports', 'mobile_prefs_student_backup.xml')
with open(backup_path, 'w', encoding='utf-8') as f:
    f.write(res.stdout)
print(f"Backed up student prefs to {backup_path} ({len(res.stdout)} chars)")

# 2. Update backend URL to active Cloudflare tunnel
old_tunnel = "https://chassis-possession-four-regard.trycloudflare.com"
new_tunnel = "https://quoted-refinance-thehun-remark.trycloudflare.com"

new_content = res.stdout.replace(old_tunnel, new_tunnel)
if "quoted-refinance-thehun-remark" not in new_content:
    print("Warning: new tunnel not present in replacement!")

# 3. Write via stdin with absolute path
p = subprocess.Popen(['adb', '-s', 'RZCY935CVJF', 'shell', 'run-as', 'com.aifaceattendance.mobile_app', 'sh', '-c', 'cat > /data/user/0/com.aifaceattendance.mobile_app/shared_prefs/FlutterSharedPreferences.xml'], stdin=subprocess.PIPE, text=True)
p.communicate(input=new_content)
print(f"Write finished with returncode: {p.returncode}")

# 4. Verify
res2 = subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'run-as', 'com.aifaceattendance.mobile_app', 'cat', 'shared_prefs/FlutterSharedPreferences.xml'], capture_output=True, text=True)
print("Updated FlutterSharedPreferences:")
print(res2.stdout)
