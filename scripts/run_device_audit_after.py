import subprocess
import time
import os
import sys

ADB_PATH = r"C:\Users\rethi\AppData\Local\Microsoft\WinGet\Packages\Google.PlatformTools_Microsoft.Winget.Source_8wekyb3d8bbwe\platform-tools\adb.exe"
DEVICE_ID = "99dece700409"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_screens_after"
XML_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_xml_after"

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(XML_DIR, exist_ok=True)

def run_adb(cmd):
    full_cmd = f"\"{ADB_PATH}\" -s {DEVICE_ID} {cmd}"
    res = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return res.stdout.strip()

def capture_screen(name):
    dev_path = f"/sdcard/{name}.png"
    local_path = os.path.join(OUTPUT_DIR, f"{name}.png")
    run_adb(f"shell screencap -p {dev_path}")
    run_adb(f"pull {dev_path} \"{local_path}\"")
    run_adb(f"shell rm {dev_path}")
    print(f"[SCREENSHOT] Saved: {name}.png ({os.path.getsize(local_path) if os.path.exists(local_path) else 0} bytes)")
    return local_path

def dump_ui(name):
    dev_path = f"/sdcard/{name}.xml"
    local_path = os.path.join(XML_DIR, f"{name}.xml")
    run_adb("shell uiautomator dump /sdcard/window_dump.xml")
    run_adb(f"pull /sdcard/window_dump.xml \"{local_path}\"")
    print(f"[UI DUMP] Saved: {name}.xml ({os.path.getsize(local_path) if os.path.exists(local_path) else 0} bytes)")
    return local_path

def send_action(action, **kwargs):
    args = [f"--es GOON_ACTION \"{action}\""]
    for k, v in kwargs.items():
        if isinstance(v, int):
            args.append(f"--ei GOON_{k.upper()} {v}")
        else:
            args.append(f"--es GOON_{k.upper()} \"{v}\"")
    arg_str = " ".join(args)
    cmd = f"shell am start -n com.aifaceattendance.mobile_app/.MainActivity {arg_str}"
    print(f"[ACTION] {action} {kwargs}")
    run_adb(cmd)
    time.sleep(2.5)

def main():
    print("=== STARTING POST-REDESIGN PHYSICAL DEVICE AUDIT ===")
    devices = run_adb("get-state")
    print(f"Device state: {devices}")
    
    # 1. Reverse port 8000
    run_adb("reverse tcp:8000 tcp:8000")
    
    # 2. Launch initial app
    print("\n--- LAUNCHING APPLICATION ---")
    run_adb("shell am start -n com.aifaceattendance.mobile_app/.MainActivity")
    time.sleep(3.0)
    capture_screen("00_login_screen")
    
    # 3. Principal Audit - Light & Dark
    print("\n--- AUDITING PRINCIPAL PANEL ---")
    send_action("AUTO_LOGIN", user="principal", pass_="12345678")
    time.sleep(3.5)
    
    prin_tabs = [
        (0, "overview"),
        (1, "departments"),
        (2, "attendance"),
        (3, "reports"),
        (4, "announcements"),
        (5, "support")
    ]
    
    for theme in ["light", "dark"]:
        print(f"\n[Principal] Testing {theme.upper()} Theme...")
        send_action("SET_THEME", theme=theme)
        time.sleep(1.5)
        
        for tab_idx, tab_name in prin_tabs:
            send_action("SET_TAB", tab=tab_idx)
            time.sleep(2.0)
            capture_screen(f"prin_{theme}_tab{tab_idx}_{tab_name}")
            if theme == "light" or tab_idx in [0, 2, 3]:
                dump_ui(f"prin_{theme}_tab{tab_idx}_{tab_name}")
            
        # Profile & sheets
        send_action("OPEN_FEATURE", feature="PROFILE")
        time.sleep(2.0)
        capture_screen(f"prin_{theme}_profile")
        run_adb("shell input keyevent 4")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="NOTIFICATIONS")
        time.sleep(2.0)
        capture_screen(f"prin_{theme}_notifications")
        run_adb("shell input keyevent 4")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="HOLIDAYS")
        time.sleep(2.0)
        capture_screen(f"prin_{theme}_holidays")
        run_adb("shell input keyevent 4")
        time.sleep(1.5)

    # 4. HOD Audit - Light & Dark
    print("\n--- AUDITING HOD PANEL ---")
    send_action("LOGOUT")
    time.sleep(2.0)
    send_action("AUTO_LOGIN", user="hod_cse", pass_="12345678")
    time.sleep(3.5)
    
    hod_tabs = [
        (0, "overview"),
        (1, "students"),
        (2, "timetable"),
        (3, "substitute"),
        (4, "support")
    ]
    
    for theme in ["light", "dark"]:
        print(f"\n[HOD] Testing {theme.upper()} Theme...")
        send_action("SET_THEME", theme=theme)
        time.sleep(1.5)
        
        for tab_idx, tab_name in hod_tabs:
            send_action("SET_TAB", tab=tab_idx)
            time.sleep(2.0)
            capture_screen(f"hod_{theme}_tab{tab_idx}_{tab_name}")
            if theme == "light" or tab_idx in [0, 2, 3]:
                dump_ui(f"hod_{theme}_tab{tab_idx}_{tab_name}")
            
        # Sheets
        send_action("OPEN_FEATURE", feature="SUBSTITUTION_SHEET")
        time.sleep(2.5)
        capture_screen(f"hod_{theme}_sheet_substitution")
        dump_ui(f"hod_{theme}_sheet_substitution")
        run_adb("shell input keyevent 4")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="NOTIFICATIONS")
        time.sleep(2.0)
        capture_screen(f"hod_{theme}_sheet_notifications")
        run_adb("shell input keyevent 4")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="MESSAGES")
        time.sleep(2.0)
        capture_screen(f"hod_{theme}_sheet_messages")
        run_adb("shell input keyevent 4")
        time.sleep(1.5)
        
        send_action("OPEN_FEATURE", feature="PROFILE")
        time.sleep(2.0)
        capture_screen(f"hod_{theme}_profile")
        run_adb("shell input keyevent 4")
        time.sleep(1.5)

    print("\n=== POST-REDESIGN PHYSICAL DEVICE AUDIT COMPLETE ===")

if __name__ == "__main__":
    main()
