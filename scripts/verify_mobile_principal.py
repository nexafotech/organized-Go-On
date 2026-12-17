import subprocess
import time
import os

DEVICE = "99dece700409"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
NEW_PASS = "Principal@123"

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
    print("--- 1. Logging into Mobile as Principal ---")
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "AUTO_LOGIN" --es "GOON_USER" "principal" --es "GOON_PASS" "{NEW_PASS}"')
    time.sleep(7)
    capture("MOB_PRINCIPAL_DASHBOARD")

    print("\n--- 2. Principal Tab 1 (Departments/Attendance) ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 1')
    time.sleep(3)
    capture("MOB_PRINCIPAL_TAB1_DEPARTMENTS")

    print("\n--- 3. Principal Tab 2 (Timetables) ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 2')
    time.sleep(3)
    capture("MOB_PRINCIPAL_TAB2_TIMETABLES")

    print("\n--- 4. Principal Tab 3 (Reports) ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 3')
    time.sleep(3)
    capture("MOB_PRINCIPAL_TAB3_REPORTS")

    print("\n--- 5. Principal Tab 4 (Profile) ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 4')
    time.sleep(3)
    capture("MOB_PRINCIPAL_TAB4_PROFILE")

    print("\nPrincipal mobile audit completed successfully!")

if __name__ == "__main__":
    main()
