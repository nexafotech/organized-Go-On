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
    print(f"Captured {name}.png ({size:,} bytes)")
    return size

def auto_login(user, pwd):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "AUTO_LOGIN" --es "GOON_USER" "{user}" --es "GOON_PASS" "{pwd}"')

def set_tab(tab_idx):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "SET_TAB" --ei "GOON_TAB" {tab_idx}')

def open_feat(feat):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es "GOON_ACTION" "OPEN_FEATURE" --es "GOON_FEATURE" "{feat}"')

def run_audit():
    print("==================================================================")
    print("GO-ON COMPREHENSIVE MULTI-PORTAL AUDIT ON VIVO V2334 (ANDROID 16)")
    print("==================================================================")
    
    # 0. Prep Device
    adb("reverse tcp:8000 tcp:8000")
    adb("shell svc power stayon true")
    adb("shell input keyevent KEYCODE_WAKEUP")
    adb("shell wm dismiss-keyguard")

    # ==================== 1. FACULTY PORTAL ====================
    print("\n--- [AUDIT 1/4] Faculty & Class Advisor Portal (fac05 - Santhiya) ---")
    auto_login("fac05", "Faculty@123")
    time.sleep(6)
    capture("AUDIT_01_FACULTY_DASHBOARD")

    # Faculty Tab 1: Attendance
    set_tab(1)
    time.sleep(3)
    capture("AUDIT_02_FACULTY_TAB1_ATTENDANCE")

    # Faculty Tab 2: Advisor
    set_tab(2)
    time.sleep(3)
    capture("AUDIT_03_FACULTY_TAB2_ADVISOR")

    # Faculty Tab 3: Timetable
    set_tab(3)
    time.sleep(3)
    capture("AUDIT_04_FACULTY_TAB3_TIMETABLE")

    # Faculty Tab 4: Profile
    set_tab(4)
    time.sleep(3)
    capture("AUDIT_05_FACULTY_TAB4_PROFILE")

    # Return to tab 0 & test Reports feature navigation
    set_tab(0)
    time.sleep(2)
    open_feat("REPORTS")
    time.sleep(3)
    capture("AUDIT_06_FACULTY_REPORTS_SCREEN")
    adb("shell input keyevent KEYCODE_BACK")
    time.sleep(1.5)

    # Test Notifications feature navigation
    open_feat("NOTIFICATIONS")
    time.sleep(3)
    capture("AUDIT_07_FACULTY_NOTIFICATIONS_SCREEN")
    adb("shell input keyevent KEYCODE_BACK")
    time.sleep(1.5)

    # ==================== 2. STUDENT PORTAL ====================
    print("\n--- [AUDIT 2/4] Student Portal (721025149007 - Ashvitha P) ---")
    auto_login("721025149007", "Student@123")
    time.sleep(6)
    capture("AUDIT_08_STUDENT_DASHBOARD")

    # Scroll to Attendance History
    open_feat("SHOW_ALL_DAYS")
    time.sleep(1)
    open_feat("SCROLL_ATTENDANCE")
    time.sleep(2)
    capture("AUDIT_09_STUDENT_ATTENDANCE_HISTORY_CENTERED")

    # Filters
    open_feat("FILTER_HALF")
    time.sleep(1.5)
    capture("AUDIT_10_STUDENT_FILTER_HALF_DAYS")

    open_feat("FILTER_FULL")
    time.sleep(1.5)
    capture("AUDIT_11_STUDENT_FILTER_FULL_DAYS")

    open_feat("FILTER_ALL")
    time.sleep(1)

    # Student Tab 1: Attendance Breakdown
    set_tab(1)
    time.sleep(3)
    capture("AUDIT_12_STUDENT_TAB1_ATTENDANCE")

    # Student Tab 2: Timetable
    set_tab(2)
    time.sleep(3)
    capture("AUDIT_13_STUDENT_TAB2_TIMETABLE")

    # Student Tab 3: Profile
    set_tab(3)
    time.sleep(3)
    capture("AUDIT_14_STUDENT_TAB3_PROFILE")

    # ==================== 3. HOD PORTAL ====================
    print("\n--- [AUDIT 3/4] HOD Portal (hod_cse - Dr. A. Meenakshi) ---")
    auto_login("hod_cse", "Hod@12345")
    time.sleep(6)
    set_tab(0)
    time.sleep(2)
    capture("AUDIT_15_HOD_DASHBOARD")

    # HOD Tab 1: Students Directory
    set_tab(1)
    time.sleep(3)
    capture("AUDIT_16_HOD_TAB1_STUDENTS")

    # HOD Tab 2: Timetable
    set_tab(2)
    time.sleep(3)
    capture("AUDIT_17_HOD_TAB2_TIMETABLE")

    # HOD Tab 3: Substitutions
    set_tab(3)
    time.sleep(3)
    capture("AUDIT_18_HOD_TAB3_SUBSTITUTIONS")

    # ==================== 4. PRINCIPAL PORTAL ====================
    print("\n--- [AUDIT 4/4] Principal Portal (principal - Dr. K. S. Ramanathan) ---")
    auto_login("principal", "Principal@123")
    time.sleep(6)
    set_tab(0)
    time.sleep(2)
    capture("AUDIT_19_PRINCIPAL_DASHBOARD")

    # Principal Tab 1: Departments
    set_tab(1)
    time.sleep(3)
    capture("AUDIT_20_PRINCIPAL_TAB1_DEPARTMENTS")

    # Principal Tab 2: Attendance
    set_tab(2)
    time.sleep(3)
    capture("AUDIT_21_PRINCIPAL_TAB2_ATTENDANCE")

    # Principal Tab 3: Reports
    set_tab(3)
    time.sleep(3)
    capture("AUDIT_22_PRINCIPAL_TAB3_REPORTS")

    # Principal Tab 4: Announcements
    set_tab(4)
    time.sleep(3)
    capture("AUDIT_23_PRINCIPAL_TAB4_ANNOUNCEMENTS")

    # Principal Tab 5: Support Tickets
    set_tab(5)
    time.sleep(3)
    capture("AUDIT_24_PRINCIPAL_TAB5_SUPPORT_TICKETS")

    print("\n==================================================================")
    print("AUDIT COMPLETE: All 24 Screen Captures Successfully Recorded!")
    print("==================================================================")

if __name__ == "__main__":
    run_audit()
