import subprocess
import time
import os
import sys
import json
import sqlite3

ADB = r"C:\Users\rethi\AppData\Local\Microsoft\WinGet\Packages\Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe\platform-tools\adb.exe"
DEVICE = "99dece700409"
EVIDENCE_BASE = r"E:\originalam\GO_ON_FINAL_AUDIT_EVIDENCE"
MOBILE_DIR = os.path.join(EVIDENCE_BASE, "mobile_screens")
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

os.makedirs(MOBILE_DIR, exist_ok=True)

test_results = []

def run_adb(cmd):
    full_cmd = f'"{ADB}" -s {DEVICE} {cmd}'
    res = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return res.stdout.strip()

def send_action(action, **kwargs):
    args = [f'--es GOON_ACTION "{action}"']
    for k, v in kwargs.items():
        param_name = "PASS" if k in ("pass_", "password") else k.upper()
        if isinstance(v, int):
            args.append(f'--ei GOON_{param_name} {v}')
        else:
            args.append(f'--es GOON_{param_name} "{v}"')
    arg_str = ' '.join(args)
    cmd = f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity {arg_str}'
    print(f"[ACTION] {action} {kwargs}")
    run_adb(cmd)

def capture_screen(test_id, screen_name, role="ALL"):
    filename = f"{test_id}_{screen_name}.png"
    dev_path = f"/sdcard/{filename}"
    local_path = os.path.join(MOBILE_DIR, filename)
    artifact_path = os.path.join(ARTIFACT_DIR, filename)
    
    run_adb(f'shell "screencap -p > {dev_path}"')
    run_adb(f'pull {dev_path} "{local_path}"')
    run_adb(f"shell rm {dev_path}")
    
    file_size = os.path.getsize(local_path) if os.path.exists(local_path) else 0
    passed = file_size > 15000  # valid image, not black screen
    
    # Also copy to artifact dir for report presentation
    if passed:
        try:
            import shutil
            shutil.copy2(local_path, artifact_path)
        except Exception:
            pass
            
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {test_id} - {screen_name} ({file_size} bytes)")
    
    test_results.append({
        "test_id": test_id,
        "role": role,
        "screen_name": screen_name,
        "status": status,
        "bytes": file_size,
        "path": local_path
    })
    return passed

def run_full_mobile_audit():
    print("==================================================")
    print("STARTING GO-ON MASTER PHYSICAL MOBILE AUDIT (v2.2.4)")
    print("Device: Xiaomi Redmi 9 (99dece700409) | Android 10")
    print("==================================================")
    
    # 1. Reverse port 8000
    run_adb("reverse tcp:8000 tcp:8000")
    print("[INIT] Reverse port 8000 active:", run_adb("reverse --list"))
    
    # Ensure awake & stayon
    run_adb("shell svc power stayon true")
    run_adb("shell input keyevent 224")
    run_adb("shell wm dismiss-keyguard")
    
    # Launch app & set backend
    print("\n--- [0. SYSTEM & LOGIN SCREEN] ---")
    send_action("SET_SERVER_URL", url="http://127.0.0.1:8000")
    time.sleep(2.0)
    send_action("LOGOUT")
    time.sleep(2.5)
    
    send_action("SET_THEME", theme="light")
    time.sleep(1.5)
    capture_screen("MOB_AUTH_01", "login_screen_light", "AUTH")
    
    send_action("SET_THEME", theme="dark")
    time.sleep(1.5)
    capture_screen("MOB_AUTH_02", "login_screen_dark", "AUTH")
    
    # ----------------------------------------------------
    # ROLE 1: PRINCIPAL (Dr. K. S. Ramanathan)
    # ----------------------------------------------------
    print("\n--- [1. PRINCIPAL PANEL AUDIT] ---")
    send_action("AUTO_LOGIN", user="principal", password="12345678")
    time.sleep(4.5)
    
    prin_tabs = [
        (0, "overview", "KPI Cards & College Attendance"),
        (1, "departments", "CSE Cyber Security Department Breakdown"),
        (2, "attendance", "Attendance Monitoring & Multi-Filter Grid"),
        (3, "reports", "Formal Export Options & Period Summaries"),
        (4, "announcements", "Campus Broadcasts & Communications"),
        (5, "support", "Open Support Tickets & Status Tracker")
    ]
    
    for theme in ["light", "dark"]:
        print(f"\n[Principal] Executing {theme.upper()} mode inspection...")
        send_action("SET_THEME", theme=theme)
        time.sleep(1.5)
        
        for tab_idx, tab_name, desc in prin_tabs:
            send_action("SET_TAB", tab=tab_idx)
            time.sleep(2.5)
            capture_screen(f"MOB_PRIN_{tab_idx+1:02d}_{theme[:1].upper()}", f"principal_{tab_name}_{theme}", "PRINCIPAL")
            
        # Sheets & Overlays
        print(f"[Principal] Inspecting Sheets ({theme})...")
        send_action("OPEN_FEATURE", feature="PROFILE")
        time.sleep(2.0)
        capture_screen(f"MOB_PRIN_07_{theme[:1].upper()}", f"principal_profile_sheet_{theme}", "PRINCIPAL")
        send_action("BACK")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="NOTIFICATIONS")
        time.sleep(2.0)
        capture_screen(f"MOB_PRIN_08_{theme[:1].upper()}", f"principal_notifications_sheet_{theme}", "PRINCIPAL")
        send_action("BACK")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="HOLIDAYS")
        time.sleep(2.0)
        capture_screen(f"MOB_PRIN_09_{theme[:1].upper()}", f"principal_holidays_sheet_{theme}", "PRINCIPAL")
        send_action("BACK")
        time.sleep(1.5)

    # ----------------------------------------------------
    # ROLE 2: HOD (Dr. A. Meenakshi - CSE)
    # ----------------------------------------------------
    print("\n--- [2. HOD PANEL AUDIT] ---")
    send_action("LOGOUT")
    time.sleep(2.0)
    send_action("AUTO_LOGIN", user="hod_cse", password="12345678")
    time.sleep(4.5)
    
    hod_tabs = [
        (0, "overview", "Department KPIs & Today Schedule"),
        (1, "students", "118 Students Roster & Filter Controls"),
        (2, "timetable", "Weekly Department Schedule Matrix"),
        (3, "substitutions", "Substitution Approvals & History"),
        (4, "support", "Department Support Tickets")
    ]
    
    for theme in ["light", "dark"]:
        print(f"\n[HOD] Executing {theme.upper()} mode inspection...")
        send_action("SET_THEME", theme=theme)
        time.sleep(1.5)
        
        for tab_idx, tab_name, desc in hod_tabs:
            send_action("SET_TAB", tab=tab_idx)
            time.sleep(2.5)
            capture_screen(f"MOB_HOD_{tab_idx+1:02d}_{theme[:1].upper()}", f"hod_{tab_name}_{theme}", "HOD")
            
        # Overlays
        print(f"[HOD] Inspecting Overlays ({theme})...")
        send_action("OPEN_FEATURE", feature="SUBSTITUTION_SHEET")
        time.sleep(2.5)
        capture_screen(f"MOB_HOD_06_{theme[:1].upper()}", f"hod_substitution_modal_{theme}", "HOD")
        send_action("BACK")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="NOTIFICATIONS")
        time.sleep(2.0)
        capture_screen(f"MOB_HOD_07_{theme[:1].upper()}", f"hod_notifications_sheet_{theme}", "HOD")
        send_action("BACK")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="MESSAGES")
        time.sleep(2.0)
        capture_screen(f"MOB_HOD_08_{theme[:1].upper()}", f"hod_broadcast_messages_{theme}", "HOD")
        send_action("BACK")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="PROFILE")
        time.sleep(2.0)
        capture_screen(f"MOB_HOD_09_{theme[:1].upper()}", f"hod_profile_sheet_{theme}", "HOD")
        send_action("BACK")
        time.sleep(1.5)

    # ----------------------------------------------------
    # ROLE 3: FACULTY (Dr. N. Suresh - fac01)
    # ----------------------------------------------------
    print("\n--- [3. FACULTY PANEL AUDIT] ---")
    send_action("LOGOUT")
    time.sleep(2.0)
    send_action("AUTO_LOGIN", user="fac01", password="FacultyPass123!")
    time.sleep(4.5)
    
    fac_tabs = [
        (0, "dashboard", "Today Classes & Quick Actions"),
        (1, "attendance", "Attendance Marking & Session History"),
        (2, "timetable", "Weekly Faculty Teaching Timetable"),
        (3, "advisor_profile", "Class Advisor & Profile Overview")
    ]
    
    for theme in ["light", "dark"]:
        print(f"\n[Faculty] Executing {theme.upper()} mode inspection...")
        send_action("SET_THEME", theme=theme)
        time.sleep(1.5)
        
        for tab_idx, tab_name, desc in fac_tabs:
            send_action("SET_TAB", tab=tab_idx)
            time.sleep(2.5)
            capture_screen(f"MOB_FAC_{tab_idx+1:02d}_{theme[:1].upper()}", f"faculty_{tab_name}_{theme}", "FACULTY")
            
        # Features
        send_action("OPEN_FEATURE", feature="NOTIFICATIONS")
        time.sleep(2.0)
        capture_screen(f"MOB_FAC_05_{theme[:1].upper()}", f"faculty_notifications_{theme}", "FACULTY")
        send_action("BACK")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="PROFILE")
        time.sleep(2.0)
        capture_screen(f"MOB_FAC_06_{theme[:1].upper()}", f"faculty_profile_{theme}", "FACULTY")
        send_action("BACK")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="REPORTS")
        time.sleep(2.0)
        capture_screen(f"MOB_FAC_07_{theme[:1].upper()}", f"faculty_reports_{theme}", "FACULTY")
        send_action("BACK")
        time.sleep(1.5)

    # ----------------------------------------------------
    # ROLE 4: STUDENT (Aadhira K - 721025149001)
    # ----------------------------------------------------
    print("\n--- [4. STUDENT PANEL AUDIT] ---")
    send_action("LOGOUT")
    time.sleep(2.0)
    send_action("AUTO_LOGIN", user="721025149001", password="StudentPass123!")
    time.sleep(4.5)
    
    stud_tabs = [
        (0, "dashboard", "Real Attendance Gauge & Streak"),
        (1, "attendance", "Subject-Wise Attendance Breakdown"),
        (2, "timetable", "Daily Class Schedule & Periods"),
        (3, "profile", "Academic & Profile Information")
    ]
    
    for theme in ["light", "dark"]:
        print(f"\n[Student] Executing {theme.upper()} mode inspection...")
        send_action("SET_THEME", theme=theme)
        time.sleep(1.5)
        
        for tab_idx, tab_name, desc in stud_tabs:
            send_action("SET_TAB", tab=tab_idx)
            time.sleep(2.5)
            capture_screen(f"MOB_STUD_{tab_idx+1:02d}_{theme[:1].upper()}", f"student_{tab_name}_{theme}", "STUDENT")
            
        # Sub-screens
        send_action("OPEN_FEATURE", feature="NOTIFICATIONS")
        time.sleep(2.0)
        capture_screen(f"MOB_STUD_05_{theme[:1].upper()}", f"student_notifications_{theme}", "STUDENT")
        send_action("BACK")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="ENROLLMENT")
        time.sleep(2.0)
        capture_screen(f"MOB_STUD_06_{theme[:1].upper()}", f"student_biometric_enrollment_{theme}", "STUDENT")
        send_action("BACK")
        time.sleep(1.5)

    # Reset clean to login
    send_action("LOGOUT")
    time.sleep(2.0)
    
    # Save test results JSON
    json_path = os.path.join(EVIDENCE_BASE, "mobile_test_results.json")
    with open(json_path, "w") as f:
        json.dump(test_results, f, indent=2)
        
    print("\n==================================================")
    print(f"MOBILE DEVICE AUDIT COMPLETE: {len(test_results)} SCREENS CAPTURED")
    print(f"Passed: {sum(1 for t in test_results if t['status'] == 'PASS')} / {len(test_results)}")
    print(f"Results saved to: {json_path}")
    print("==================================================")

if __name__ == "__main__":
    run_full_mobile_audit()
