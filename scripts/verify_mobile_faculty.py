import subprocess
import time
import os

DEVICE = "99dece700409"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def adb(cmd):
    res = subprocess.run(f"adb -s {DEVICE} {cmd}", shell=True, capture_output=True, text=True)
    return res.stdout.strip()

def capture(name):
    adb(f"shell screencap -p /sdcard/{name}.png")
    time.sleep(1)
    local_path = os.path.join(ARTIFACT_DIR, f"{name}.png")
    adb(f'pull /sdcard/{name}.png "{local_path}"')
    print(f"Captured: {name}.png ({os.path.getsize(local_path) if os.path.exists(local_path) else 0} bytes)")

def main():
    print("--- 1. Logging in as Faculty fac05 ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "AUTO_LOGIN" --es "GOON_USER" "fac05" --es "GOON_PASS" "Faculty@123"')
    time.sleep(7)
    capture("MOB_FACULTY_DASHBOARD")

    print("--- 2. Faculty Tab 1 (Attendance) ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 1')
    time.sleep(3)
    capture("MOB_FACULTY_TAB1_ATTENDANCE")

    print("--- 3. Faculty Tab 2 (Timetable) ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 2')
    time.sleep(3)
    capture("MOB_FACULTY_TAB2_TIMETABLE")

    print("--- 4. Faculty Tab 3 (Profile) ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 3')
    time.sleep(3)
    capture("MOB_FACULTY_TAB3_PROFILE")

    print("Faculty mobile audit completed successfully!")

if __name__ == "__main__":
    main()
