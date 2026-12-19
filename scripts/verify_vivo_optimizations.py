import subprocess
import time
import os

DEVICE = "10BE3H02PL0007Y"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def adb(cmd):
    return subprocess.run(f"adb -s {DEVICE} {cmd}", shell=True, capture_output=True, text=True).stdout.strip()

def capture(name):
    out_path = os.path.join(ARTIFACT_DIR, f"{name}.png")
    with open(out_path, "wb") as f:
        subprocess.run(f"adb -s {DEVICE} exec-out screencap -p", shell=True, stdout=f)
    size = os.path.getsize(out_path) if os.path.exists(out_path) else 0
    print(f"Captured {name}.png ({size} bytes)")
    return size

def auto_login(user, pwd):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "AUTO_LOGIN" --es "GOON_USER" "{user}" --es "GOON_PASS" "{pwd}"')

def set_tab(tab_idx):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" {tab_idx}')

def open_feat(feat):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "OPEN_FEATURE" --es "GOON_FEATURE" "{feat}"')

def main():
    print("=== Verifying UI Optimizations on Vivo V2334 (Android 16) ===")
    adb("reverse tcp:8000 tcp:8000")
    adb("shell svc power stayon true")
    adb("shell input keyevent KEYCODE_WAKEUP")
    adb("shell wm dismiss-keyguard")

    # 1. Faculty Dashboard Optimization (Schedule Header & View Timetable Button)
    print("\n[VERIFICATION 1/3] Faculty Dashboard Schedule Header...")
    auto_login("fac05", "Faculty@123")
    time.sleep(5)
    capture("VIVO_FACULTY_01_DASHBOARD_OPTIMIZED")

    # 2. Principal Portal Support Tickets Optimization (Full Width Titles & Header Badges)
    print("\n[VERIFICATION 2/3] Principal Support Tickets Tab...")
    auto_login("principal", "Principal@123")
    time.sleep(5)
    set_tab(5)
    time.sleep(4)
    capture("VIVO_PRINCIPAL_06_TAB5_SUPPORT_OPTIMIZED")

    # 3. Student Attendance History Scroll & Centering Optimization
    print("\n[VERIFICATION 3/3] Student Attendance History...")
    auto_login("721025149007", "Student@123")
    time.sleep(5)
    open_feat("SHOW_ALL_DAYS")
    time.sleep(1)
    open_feat("SCROLL_ATTENDANCE")
    time.sleep(2)
    capture("VIVO_STUDENT_02_ATTENDANCE_HISTORY_OPTIMIZED")

    print("\n=== Verification Complete! ===")

if __name__ == "__main__":
    main()
