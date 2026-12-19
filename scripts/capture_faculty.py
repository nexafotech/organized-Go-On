import subprocess
import time
import os

DEVICE = "10BE3H02PL0007Y"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def adb(cmd):
    return subprocess.run(f"adb -s {DEVICE} {cmd}", shell=True, capture_output=True, text=True).stdout.strip()

print("Triggering Faculty login...")
adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "AUTO_LOGIN" --es "GOON_USER" "fac05" --es "GOON_PASS" "Faculty@123"')
time.sleep(6)

out_path = os.path.join(ARTIFACT_DIR, "VIVO_FACULTY_01_DASHBOARD_OPTIMIZED.png")
with open(out_path, "wb") as f:
    subprocess.run(f"adb -s {DEVICE} exec-out screencap -p", shell=True, stdout=f)
print("Captured Faculty Dashboard! Size:", os.path.getsize(out_path))
