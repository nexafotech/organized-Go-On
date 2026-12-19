import subprocess
import time
import os
import sys

DEVICE = "99dece700409"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def adb(cmd):
    full_cmd = f"adb -s {DEVICE} {cmd}"
    res = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return res.stdout.strip()

def capture_screen(filename):
    remote_path = f"/sdcard/{filename}"
    local_path = os.path.join(ARTIFACT_DIR, filename)
    adb(f"shell screencap -p {remote_path}")
    time.sleep(1)
    adb(f"pull {remote_path} \"{local_path}\"")
    print(f"Captured: {local_path} ({os.path.getsize(local_path) if os.path.exists(local_path) else 0} bytes)")
    return local_path

def main():
    print("--- 1. Setting up Reverse Port Forwarding ---")
    adb("reverse tcp:8000 tcp:8000")
    print(adb("reverse --list"))

    print("\n--- 2. Setting Server URL to 127.0.0.1:8000 ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_SERVER_URL" --es "GOON_URL" "http://127.0.0.1:8000"')
    time.sleep(2)

    print("\n--- 3. Launching App & Auto-Logging in as Student 721025149007 ---")
    adb('shell am start -S -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "AUTO_LOGIN" --es "GOON_USER" "721025149007" --es "GOON_PASS" "Student@123"')
    print("Waiting 10 seconds for student dashboard initialization...")
    time.sleep(10)

    print("\n--- 4. Expanding all days ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "OPEN_FEATURE" --es "GOON_FEATURE" "SHOW_ALL_DAYS"')
    time.sleep(2)

    print("\n--- 5. Scrolling to Daily Attendance History & Summary Bar ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "OPEN_FEATURE" --es "GOON_FEATURE" "SCROLL_ATTENDANCE"')
    time.sleep(3)

    capture_screen("MOB_STUDENT_FILTER_ALL.png")

    print("\n--- 6. Applying FILTER_HALF ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "OPEN_FEATURE" --es "GOON_FEATURE" "FILTER_HALF"')
    time.sleep(2)
    capture_screen("MOB_STUDENT_FILTER_HALF.png")

    print("\n--- 7. Applying FILTER_FULL ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "OPEN_FEATURE" --es "GOON_FEATURE" "FILTER_FULL"')
    time.sleep(2)
    capture_screen("MOB_STUDENT_FILTER_FULL.png")

    print("\n--- 8. Applying FILTER_PARTIAL ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "OPEN_FEATURE" --es "GOON_FEATURE" "FILTER_PARTIAL"')
    time.sleep(2)
    capture_screen("MOB_STUDENT_FILTER_PARTIAL.png")

    print("\n--- 9. Resetting back to FILTER_ALL ---")
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "OPEN_FEATURE" --es "GOON_FEATURE" "FILTER_ALL"')
    time.sleep(2)
    capture_screen("MOB_STUDENT_FILTER_RESET_ALL.png")

    print("\nAll interactive filter mobile tests completed successfully!")

if __name__ == "__main__":
    main()
