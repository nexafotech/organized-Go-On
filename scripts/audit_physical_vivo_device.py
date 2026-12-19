import os
import sys
import time
import subprocess
import requests

DEVICE = "10BE3H02PL0007Y"
OUTPUT_DIR = r"e:\originalam\GO-ON_FINAL_AUDIT\SCREENSHOTS\MOBILE"
VIDEO_DIR = r"e:\originalam\GO-ON_FINAL_AUDIT\VIDEO_EVIDENCE\MOBILE_WORKFLOWS"
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)

def adb(cmd):
    full_cmd = f"adb -s {DEVICE} {cmd}"
    res = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return res.stdout.strip()

def capture(filename):
    dest = os.path.join(OUTPUT_DIR, filename)
    with open(dest, "wb") as f:
        subprocess.run(f"adb -s {DEVICE} exec-out screencap -p", shell=True, stdout=f)
    if os.path.exists(dest):
        print(f"Captured: {filename} ({os.path.getsize(dest)} bytes)")
    else:
        print(f"FAILED to capture: {filename}")
    return dest

def set_server_url(url="http://127.0.0.1:8000"):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es GOON_ACTION SET_SERVER_URL --es GOON_URL {url}')
    time.sleep(1.5)

def logout():
    adb('shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es GOON_ACTION LOGOUT')
    time.sleep(2)

def set_theme(mode="light"):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es GOON_ACTION SET_THEME --es GOON_THEME {mode}')
    time.sleep(1.5)

def auto_login(username, password):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es GOON_ACTION AUTO_LOGIN --es GOON_USER {username} --es GOON_PASS {password}')
    time.sleep(4)

def set_tab(idx):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es GOON_ACTION SET_TAB --ei GOON_TAB {idx}')
    time.sleep(2)

def open_feature(feat):
    adb(f'shell am start -n com.aifaceattendance.mobile_app/.MainActivity --es GOON_ACTION OPEN_FEATURE --es GOON_FEATURE {feat}')
    time.sleep(2)

def main():
    print("=== STARTING PHYSICAL VIVO V2334 (ANDROID 16) AUDIT ===")
    
    # 1. Device Setup
    print("[1/10] Setting up device connection & waking screen...")
    adb("reverse tcp:8000 tcp:8000")
    adb("shell svc power stayon true")
    adb("shell input keyevent KEYCODE_WAKEUP")
    adb("shell wm dismiss-keyguard")
    
    # 2. Start Screen Recording in Background
    print("[2/10] Starting on-device screen recording...")
    # Clean previous record if any
    adb("shell rm -f /sdcard/vivo_workflow.mp4")
    # Launch screenrecord in background
    rec_proc = subprocess.Popen(
        f"adb -s {DEVICE} shell screenrecord --size 720x1600 --time-limit 120 /sdcard/vivo_workflow.mp4",
        shell=True
    )
    time.sleep(2)

    # 3. Setup App & Login Screen in Light Theme
    print("[3/10] Configuring server URL and capturing Light Login Screen...")
    set_server_url()
    logout()
    set_theme("light")
    capture("VIVO_01_LOGIN_LIGHT.png")

    # 4. Login Screen in Dark Theme
    print("[4/10] Switching to Dark Theme and capturing Dark Login Screen...")
    set_theme("dark")
    capture("VIVO_02_LOGIN_DARK.png")
    # Switch back to light or keep dark
    set_theme("light")

    # 5. Student Portal Verification
    print("[5/10] Student Portal Verification (Dashboard, Timetable, Gauge)...")
    auto_login("721025149001", "StudentPass123!")
    capture("VIVO_03_STUDENT_DASHBOARD.png")
    set_tab(1) # Timetable tab
    capture("VIVO_04_STUDENT_TIMETABLE.png")
    set_tab(2) # Attendance / History tab
    open_feature("SHOW_ALL_DAYS")
    capture("VIVO_05_STUDENT_ATTENDANCE.png")

    # 6. Faculty Portal Verification
    print("[6/10] Faculty Portal Verification (Dashboard & Timetable)...")
    logout()
    auto_login("fac01", "FacultyPass123!")
    capture("VIVO_06_FACULTY_DASHBOARD.png")
    set_tab(1) # Schedule / Timetable tab
    capture("VIVO_07_FACULTY_TIMETABLE.png")

    # 7. HOD Portal Verification
    print("[7/10] HOD Portal Verification (Dashboard & Substitutions)...")
    logout()
    auto_login("hod_cse", "HodPass123!")
    capture("VIVO_08_HOD_DASHBOARD.png")
    set_tab(2) # Substitution tab
    capture("VIVO_09_HOD_SUBSTITUTIONS.png")

    # 8. Principal Portal Verification
    print("[8/10] Principal Portal Verification (Dashboard & Support)...")
    logout()
    auto_login("principal", "PrincipalPass123!")
    capture("VIVO_10_PRINCIPAL_DASHBOARD.png")
    set_tab(4) # Support or Reports tab
    capture("VIVO_11_PRINCIPAL_SUPPORT.png")

    # 9. Push Notification & Notification Shade
    print("[9/10] Dispatching Push Notification and capturing Android Notification Shade...")
    try:
        token_res = requests.post("http://127.0.0.1:8000/api/v1/auth/token", data={"username": "admin", "password": "AdminPass123!"})
        if token_res.status_code == 200:
            adm_token = token_res.json().get("access_token")
            headers = {"Authorization": f"Bearer {adm_token}"}
            notif_payload = {
                "title": "Go-On Mobile Physical Audit",
                "message": "Physical verification confirmed on Vivo V2334 (Android 16).",
                "audience": "ALL",
                "priority": "HIGH"
            }
            n_res = requests.post("http://127.0.0.1:8000/api/v1/notifications/broadcast", json=notif_payload, headers=headers)
            print("  Notification broadcast status:", n_res.status_code)
    except Exception as e:
        print("  Error triggering notification:", e)
    
    time.sleep(2)
    # Pull down status bar / notifications
    adb("shell cmd statusbar expand-notifications")
    time.sleep(2)
    capture("VIVO_12_NOTIFICATION_SHADE.png")
    adb("shell cmd statusbar collapse")
    time.sleep(1)

    # 10. Stop Recording and Pull Video
    print("[10/10] Stopping screen recording and downloading video...")
    try:
        # Kill screenrecord process on device
        adb("shell pkill -2 screenrecord")
        time.sleep(3)
        rec_proc.terminate()
    except Exception as e:
        print("Recording termination:", e)

    local_video = os.path.join(VIDEO_DIR, "VIVO_PHYSICAL_DEVICE_WORKFLOW.mp4")
    adb(f"pull /sdcard/vivo_workflow.mp4 \"{local_video}\"")
    if os.path.exists(local_video):
        print(f"SUCCESS: Downloaded physical recording: {local_video} ({os.path.getsize(local_video)} bytes)")
    else:
        print(f"FAILED to download {local_video}")

    print("\n=== PHYSICAL DEVICE VERIFICATION COMPLETE ===")

if __name__ == "__main__":
    main()
