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
    print("--- 1. Logging in as HOD CSE ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "AUTO_LOGIN" --es "GOON_USER" "hod_cse" --es "GOON_PASS" "Hod@12345"')
    time.sleep(7)
    capture("MOB_HOD_DASHBOARD")

    print("--- 2. HOD Tab 1 ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 1')
    time.sleep(3)
    capture("MOB_HOD_TAB1")

    print("--- 3. HOD Tab 2 ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 2')
    time.sleep(3)
    capture("MOB_HOD_TAB2")

    print("--- 4. HOD Tab 3 ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 3')
    time.sleep(3)
    capture("MOB_HOD_TAB3")

    print("--- 5. HOD Tab 4 ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" 4')
    time.sleep(3)
    capture("MOB_HOD_TAB4")

    print("HOD mobile audit completed successfully!")

if __name__ == "__main__":
    main()
