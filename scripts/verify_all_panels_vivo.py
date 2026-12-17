import os
import subprocess
import time

DEVICE = "10BE3H02PL0007Y"
EVIDENCE_DIR = os.path.abspath("GO-ON_FINAL_AUDIT/SCREENSHOTS_EVIDENCE/VIVO_V228")
os.makedirs(EVIDENCE_DIR, exist_ok=True)

def adb(cmd):
    full_cmd = ["adb", "-s", DEVICE] + cmd
    return subprocess.check_output(full_cmd)

def tap(x, y):
    adb(["shell", "input", "tap", str(x), str(y)])
    time.sleep(1.0)

def type_text(text):
    # escape special chars for adb shell input text
    # e.g. ! needs escaping or keyevent
    for ch in text:
        if ch == "!":
            adb(["shell", "input", "keyevent", "KEYCODE_1"]) # or quote
        else:
            adb(["shell", "input", "text", ch])
    time.sleep(0.5)

def clear_field():
    adb(["shell", "input", "keyevent", "KEYCODE_MOVE_END"])
    for _ in range(30):
        adb(["shell", "input", "keyevent", "KEYCODE_DEL"])
    time.sleep(0.3)

def hide_keyboard():
    adb(["shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(0.8)

def capture_screen(name):
    out = os.path.join(EVIDENCE_DIR, name)
    raw = adb(["exec-out", "screencap", "-p"])
    with open(out, "wb") as f:
        f.write(raw)
    print(f"Captured: {out} ({len(raw)} bytes)")
    return out

def login(username, password):
    print(f"--> Logging in as: {username} ...")
    # Tap username
    tap(540, 1440)
    clear_field()
    # input text via adb
    adb(["shell", "input", "text", username])
    time.sleep(0.5)

    # Tap password
    tap(540, 1610)
    clear_field()
    # For password like PrincipalPass123!
    # Type characters safe
    for ch in password:
        if ch == '!':
            # keyevent 111 or input text with escaping
            subprocess.run(["adb", "-s", DEVICE, "shell", "input", "text", "\\!"])
        else:
            adb(["shell", "input", "text", ch])
    time.sleep(0.5)

    # Hide keyboard
    hide_keyboard()
    # Tap Sign In
    tap(540, 1900)
    time.sleep(4.0)

def main():
    print("Starting automated test on Vivo V2334...")
    # Step 1: Login Principal
    login("principal", "PrincipalPass123!")
    capture_screen("02_VIVO_PRINCIPAL_OVERVIEW.png")

    # Inspect TabBar positions:
    # Principal TabBar has 6 tabs across 1080px width:
    # Tab 0 (Overview): ~90
    # Tab 1 (Departments): ~270
    # Tab 2 (Attendance): ~450
    # Tab 3 (Reports): ~630
    # Tab 4 (Announcements): ~810
    # Tab 5 (Support): ~990
    # TabBar y coordinate is around y=360-400
    tab_y = 390
    print("Navigating Principal tabs...")
    # Departments
    tap(270, tab_y)
    time.sleep(2.0)
    capture_screen("03_VIVO_PRINCIPAL_DEPARTMENTS.png")

    # Attendance
    tap(450, tab_y)
    time.sleep(2.0)
    capture_screen("04_VIVO_PRINCIPAL_ATTENDANCE.png")

    # Reports
    tap(630, tab_y)
    time.sleep(2.0)
    capture_screen("05_VIVO_PRINCIPAL_REPORTS.png")

    # Announcements (TabBar may be scrollable or tabs swipeable)
    # Let's swipe TabBar left:
    adb(["shell", "input", "swipe", "900", str(tab_y), "200", str(tab_y), "300"])
    time.sleep(1.0)
    tap(750, tab_y)
    time.sleep(2.0)
    capture_screen("06_VIVO_PRINCIPAL_ANNOUNCEMENTS.png")

    # Support
    tap(950, tab_y)
    time.sleep(2.0)
    capture_screen("07_VIVO_PRINCIPAL_SUPPORT.png")

    print("Principal portal verification complete!")

if __name__ == "__main__":
    main()
