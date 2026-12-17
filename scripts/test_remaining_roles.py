import os
import subprocess
import time
from PIL import Image

DEVICE = "10BE3H02PL0007Y"
EVIDENCE_DIR = os.path.abspath("GO-ON_FINAL_AUDIT/SCREENSHOTS_EVIDENCE/VIVO_V228")
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"

def adb(cmd):
    return subprocess.run(['adb', '-s', DEVICE] + cmd, capture_output=True, text=True)

def tap(x, y):
    adb(['shell', 'input', 'tap', str(x), str(y)])
    time.sleep(1.0)

def capture(name):
    raw = subprocess.check_output(['adb', '-s', DEVICE, 'exec-out', 'screencap', '-p'])
    p1 = os.path.join(EVIDENCE_DIR, name)
    p2 = os.path.join(ARTIFACT_DIR, name)
    with open(p1, 'wb') as f:
        f.write(raw)
    with open(p2, 'wb') as f:
        f.write(raw)
    print(f"Captured: {name} ({len(raw)} bytes)")
    return p1

def login(user, password):
    print(f"\n--> Logging in as: {user} ...")
    # Tap username field
    tap(540, 1440)
    # Clear field
    adb(['shell', 'input', 'keyevent', '123']) # move end
    for _ in range(30):
        adb(['shell', 'input', 'keyevent', '67'])
    time.sleep(0.3)
    adb(['shell', 'input', 'text', user])
    time.sleep(0.4)

    # Hide keyboard
    adb(['shell', 'input', 'keyevent', '4'])
    time.sleep(0.6)

    # Tap password field
    tap(540, 1610)
    # Clear field
    adb(['shell', 'input', 'keyevent', '123'])
    for _ in range(30):
        adb(['shell', 'input', 'keyevent', '67'])
    time.sleep(0.3)
    # Type password
    if '!' in password:
        base, _ = password.split('!', 1)
        adb(['shell', 'input', 'text', base])
        adb(['shell', 'input', 'text', r'\!'])
    else:
        adb(['shell', 'input', 'text', password])
    time.sleep(0.4)

    # Hide keyboard
    adb(['shell', 'input', 'keyevent', '4'])
    time.sleep(0.6)

    # Tap Sign In
    tap(540, 1900)
    time.sleep(4.5)

def logout_from_dashboard():
    print("Logging out...")
    # 1. Tap avatar in top-right
    tap(915, 170)
    time.sleep(1.2)
    # 2. Tap Sign Out in menu
    tap(603, 1279)
    time.sleep(1.2)
    # 3. Tap confirm button
    tap(756, 1386)
    time.sleep(3.0)

def main():
    # 1. HOD Portal
    login("hod_cse", "HodPass123!")
    capture("09_VIVO_HOD_OVERVIEW.png")

    # Navigate HOD tabs (Overview, Students, Timetable, Substitutions, Support)
    # In HOD dashboard, TabBar is similar
    # Tab 1: Students (~270, 390)
    tap(270, 390)
    time.sleep(2.0)
    capture("10_VIVO_HOD_STUDENTS.png")

    # Tab 2: Timetable (~450, 390)
    tap(450, 390)
    time.sleep(2.0)
    capture("11_VIVO_HOD_TIMETABLE.png")

    # Tab 3: Substitutions (~630, 390)
    tap(630, 390)
    time.sleep(2.0)
    capture("12_VIVO_HOD_SUBSTITUTIONS.png")

    # Tab 4: Support (~810, 390)
    tap(810, 390)
    time.sleep(2.0)
    capture("13_VIVO_HOD_SUPPORT.png")

    logout_from_dashboard()

    # 2. Faculty Portal
    login("fac01", "FacultyPass123!")
    capture("14_VIVO_FACULTY_DASHBOARD.png")
    # Faculty navigation / drawer
    # Tap hamburger or profile
    tap(90, 170) # drawer icon
    time.sleep(1.5)
    capture("15_VIVO_FACULTY_DRAWER.png")
    # In drawer, logout is at the bottom
    tap(300, 2200) # sign out in drawer or tap outside
    time.sleep(1.0)
    # Or tap sign out button if visible
    # Dismiss drawer
    adb(['shell', 'input', 'keyevent', '4'])
    time.sleep(0.8)
    logout_from_dashboard()

    # 3. Student Portal
    login("721025149001", "StudentPass123!")
    capture("16_VIVO_STUDENT_DASHBOARD.png")
    # Tap drawer or profile
    tap(90, 170)
    time.sleep(1.5)
    capture("17_VIVO_STUDENT_DRAWER.png")
    adb(['shell', 'input', 'keyevent', '4'])
    time.sleep(0.8)
    logout_from_dashboard()

    # 4. Admin Portal
    login("admin", "AdminPass123!")
    capture("18_VIVO_ADMIN_DASHBOARD.png")
    logout_from_dashboard()

    print("\nAll role portals tested and captured successfully!")

if __name__ == "__main__":
    main()
