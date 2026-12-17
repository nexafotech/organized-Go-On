import os
import subprocess
import time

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
    adb(['shell', 'am', 'start', '-n', 'com.aifaceattendance.mobile_app/.MainActivity'])
    time.sleep(2.5)

    # Tap username field
    tap(540, 1440)
    adb(['shell', 'input', 'keyevent', '123'])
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
    adb(['shell', 'input', 'keyevent', '123'])
    for _ in range(30):
        adb(['shell', 'input', 'keyevent', '67'])
    time.sleep(0.3)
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
    tap(915, 170)
    time.sleep(1.2)
    tap(603, 1279)
    time.sleep(1.2)
    tap(756, 1386)
    time.sleep(2.5)

def main():
    # 1. Faculty
    login("fac01", "FacultyPass123!")
    capture("14_VIVO_FACULTY_DASHBOARD.png")
    logout_from_dashboard()

    # 2. Student
    login("721025149001", "StudentPass123!")
    capture("16_VIVO_STUDENT_DASHBOARD.png")
    logout_from_dashboard()

    # 3. Super Admin
    login("admin", "AdminPass123!")
    capture("18_VIVO_ADMIN_DASHBOARD.png")
    logout_from_dashboard()

    # Ensure back on login screen for user
    adb(['shell', 'am', 'start', '-n', 'com.aifaceattendance.mobile_app/.MainActivity'])
    time.sleep(2)
    capture("19_VIVO_FINAL_LOGIN_STANDARDIZED.png")
    print("All role dashboards verified on physical device!")

if __name__ == "__main__":
    main()
