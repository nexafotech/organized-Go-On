import subprocess
import time
import os

backup_file = "reports/mobile_prefs_student_backup.xml"
with open(backup_file, "r", encoding="utf-8") as f:
    student_xml = f.read()

# Push to /data/local/tmp
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'push', backup_file, '/data/local/tmp/student_prefs.xml'], check=True)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'chmod', '777', '/data/local/tmp/student_prefs.xml'], check=True)

# Copy to app shared_prefs
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'run-as', 'com.aifaceattendance.mobile_app', 'cp', '/data/local/tmp/student_prefs.xml', 'shared_prefs/FlutterSharedPreferences.xml'], check=True)
print("Student preferences restored.")

# Force stop and restart app
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'am', 'force-stop', 'com.aifaceattendance.mobile_app'], check=True)
time.sleep(1)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'am', 'start', '-n', 'com.aifaceattendance.mobile_app/.MainActivity'], check=True)
print("Restarted app. Waiting 5s for student dashboard...")
time.sleep(5)

# Verify screen
evidence_png = r"E:\originalam\reports\go-On_Visual_Regression_Evidence\mobile_student_session_restored.png"
subprocess.run(f'adb -s RZCY935CVJF exec-out screencap -p > "{evidence_png}"', shell=True, check=True)
print(f"Captured restored student screen to {evidence_png}")
