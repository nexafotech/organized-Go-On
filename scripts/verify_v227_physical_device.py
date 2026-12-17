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
    print("=== STARTING V2.2.7 PHYSICAL DEVICE VERIFICATION ===")
    adb("reverse tcp:8000 tcp:8000")
    adb("shell svc power stayon true")
    adb("shell input keyevent KEYCODE_WAKEUP")
    adb("shell wm dismiss-keyguard")

    # Start screen recording
    adb("shell rm -f /sdcard/vivo_v227_workflow.mp4")
    rec_proc = subprocess.Popen(
        f"adb -s {DEVICE} shell screenrecord --size 720x1600 --time-limit 120 /sdcard/vivo_v227_workflow.mp4",
        shell=True
    )
    time.sleep(2)

    # 1. Login Light & Dark
    set_server_url()
    logout()
    set_theme("light")
    capture("V227_AFTER_01_LOGIN_LIGHT.png")

    set_theme("dark")
    capture("V227_AFTER_02_LOGIN_DARK.png")
    set_theme("light")

    # 2. Student Dashboard, Timetable, Gauge (10.5sp)
    auto_login("721025149001", "StudentPass123!")
    capture("V227_AFTER_03_STUDENT_DASHBOARD.png")
    set_tab(1)
    capture("V227_AFTER_04_STUDENT_TIMETABLE.png")
    set_tab(2)
    open_feature("SHOW_ALL_DAYS")
    capture("V227_AFTER_05_STUDENT_ATTENDANCE.png")

    # 3. Faculty Dashboard & Schedule
    logout()
    auto_login("fac01", "FacultyPass123!")
    capture("V227_AFTER_06_FACULTY_DASHBOARD.png")
    set_tab(1)
    capture("V227_AFTER_07_FACULTY_TIMETABLE.png")

    # 4. HOD Dashboard & Substitutions (10.5sp badges)
    logout()
    auto_login("hod_cse", "HodPass123!")
    capture("V227_AFTER_08_HOD_DASHBOARD.png")
    set_tab(2)
    capture("V227_AFTER_09_HOD_SUBSTITUTIONS.png")

    # 5. Principal Dashboard & Responsive Dialog (Fixed BoxConstraints!)
    logout()
    auto_login("principal", "PrincipalPass123!")
    capture("V227_AFTER_10_PRINCIPAL_DASHBOARD.png")
    set_tab(4)
    capture("V227_AFTER_11_PRINCIPAL_REPORTS.png")

    # Stop recording & pull video
    try:
        adb("shell pkill -2 screenrecord")
        time.sleep(3)
        rec_proc.terminate()
    except Exception as e:
        print("Rec stop error:", e)

    local_vid = os.path.join(VIDEO_DIR, "VIVO_V227_PHYSICAL_WORKFLOW.mp4")
    adb(f"pull /sdcard/vivo_v227_workflow.mp4 \"{local_vid}\"")
    if os.path.exists(local_vid):
        print(f"SUCCESS: Pull v2.2.7 video: {local_vid} ({os.path.getsize(local_vid)} bytes)")
    
    print("=== V2.2.7 VERIFICATION COMPLETE ===")

if __name__ == "__main__":
    main()
