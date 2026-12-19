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
    print("=== Complete Multi-Portal Test Suite on Vivo V2334 (Android 16) ===")
    adb("reverse tcp:8000 tcp:8000")
    adb("shell svc power stayon true")
    adb("shell input keyevent KEYCODE_WAKEUP")
    adb("shell wm dismiss-keyguard")
    
    # ---------------- 1. STUDENT PORTAL ----------------
    print("\n[PORTAL 1/4] Testing Student Portal (Ashvitha P - 721025149007)...")
    auto_login("721025149007", "Student@123")
    time.sleep(6)
    capture("VIVO_STUDENT_01_DASHBOARD")

    open_feat("SHOW_ALL_DAYS")
    time.sleep(1)
    open_feat("SCROLL_ATTENDANCE")
    time.sleep(2)
    capture("VIVO_STUDENT_02_ATTENDANCE_HISTORY")

    open_feat("FILTER_HALF")
    time.sleep(1.5)
    capture("VIVO_STUDENT_03_FILTER_HALF")

    open_feat("FILTER_FULL")
    time.sleep(1.5)
    capture("VIVO_STUDENT_03b_FILTER_FULL")

    open_feat("FILTER_PARTIAL")
    time.sleep(1.5)
    capture("VIVO_STUDENT_03c_FILTER_PARTIAL")

    open_feat("FILTER_ALL")
    time.sleep(1)

    # Tab 1: Attendance
    set_tab(1)
    time.sleep(3)
    capture("VIVO_STUDENT_04_TAB1_ATTENDANCE")

    # Tab 2: Timetable
    set_tab(2)
    time.sleep(3)
    capture("VIVO_STUDENT_05_TAB2_TIMETABLE")

    # Tab 3: Profile
    set_tab(3)
    time.sleep(3)
    capture("VIVO_STUDENT_06_TAB3_PROFILE")

    # ---------------- 2. FACULTY PORTAL ----------------
    print("\n[PORTAL 2/4] Testing Faculty & Advisor Portal (Santhiya - fac05)...")
    auto_login("fac05", "Faculty@123")
    time.sleep(6)
    capture("VIVO_FACULTY_01_DASHBOARD")

    # Tab 1: Attendance
    set_tab(1)
    time.sleep(3)
    capture("VIVO_FACULTY_02_TAB1_ATTENDANCE")

    # Tab 2: Advisor
    set_tab(2)
    time.sleep(3)
    capture("VIVO_FACULTY_03_TAB2_ADVISOR")

    # Tab 3: Timetable
    set_tab(3)
    time.sleep(3)
    capture("VIVO_FACULTY_04_TAB3_TIMETABLE")

    # Tab 4: Profile
    set_tab(4)
    time.sleep(3)
    capture("VIVO_FACULTY_05_TAB4_PROFILE")

    # ---------------- 3. HOD PORTAL ----------------
    print("\n[PORTAL 3/4] Testing HOD Portal (Dr. A. Meenakshi - hod_cse)...")
    auto_login("hod_cse", "Hod@12345")
    time.sleep(6)
    set_tab(0)
    time.sleep(2)
    capture("VIVO_HOD_01_OVERVIEW")

    # Tab 1: Students
    set_tab(1)
    time.sleep(3)
    capture("VIVO_HOD_02_TAB1_STUDENTS")

    # Tab 2: Timetable
    set_tab(2)
    time.sleep(3)
    capture("VIVO_HOD_03_TAB2_TIMETABLE")

    # Tab 3: Substitutions
    set_tab(3)
    time.sleep(3)
    capture("VIVO_HOD_04_TAB3_SUBSTITUTIONS")

    # ---------------- 4. PRINCIPAL PORTAL ----------------
    print("\n[PORTAL 4/4] Testing Principal Portal (Dr. K. S. Ramanathan - principal)...")
    auto_login("principal", "Principal@123")
    time.sleep(6)
    set_tab(0)
    time.sleep(2)
    capture("VIVO_PRINCIPAL_01_DASHBOARD")

    # Tab 1: Departments
    set_tab(1)
    time.sleep(3)
    capture("VIVO_PRINCIPAL_02_TAB1_DEPARTMENTS")

    # Tab 2: Attendance
    set_tab(2)
    time.sleep(3)
    capture("VIVO_PRINCIPAL_03_TAB2_ATTENDANCE")

    # Tab 3: Reports
    set_tab(3)
    time.sleep(3)
    capture("VIVO_PRINCIPAL_04_TAB3_REPORTS")

    # Tab 4: Announcements
    set_tab(4)
    time.sleep(3)
    capture("VIVO_PRINCIPAL_05_TAB4_ANNOUNCEMENTS")

    # Tab 5: Support
    set_tab(5)
    time.sleep(3)
    capture("VIVO_PRINCIPAL_06_TAB5_SUPPORT")

    print("\n=== All Portals Tested & Captured on Vivo V2334! ===")

if __name__ == "__main__":
    main()
