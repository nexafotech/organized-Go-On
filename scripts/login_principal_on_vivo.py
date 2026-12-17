import subprocess
import time

def adb(cmd):
    full_cmd = f"adb -s 10BE3H02PL0007Y {cmd}"
    res = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return res.stdout.strip()

# Hide keyboard
adb("shell input keyevent 111")
time.sleep(0.5)

# Tap username field
adb("shell input tap 400 1300")
time.sleep(0.3)
# Select all and delete (or keyevent 123 to move end then backspace 30 times)
adb("shell input keyevent 123")
for _ in range(30):
    adb("shell input keyevent 67")
time.sleep(0.3)
adb("shell input text 'principal'")
time.sleep(0.3)

# Press Tab to focus password
adb("shell input keyevent 61")
time.sleep(0.3)
adb("shell input keyevent 123")
for _ in range(30):
    adb("shell input keyevent 67")
time.sleep(0.3)
adb("shell input text 'PrincipalPass123!'")
time.sleep(0.3)

# Hide keyboard
adb("shell input keyevent 111")
time.sleep(0.5)

# Press Tab twice to focus Sign In or tap Sign In button
# In portrait without keyboard, Sign In button is around y=1770
adb("shell input tap 540 1770")
time.sleep(3.5)

subprocess.run('cmd /c "adb -s 10BE3H02PL0007Y exec-out screencap -p > C:\\Users\\rethi\\.gemini\\antigravity\\brain\\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\\02_VIVO_V229_PRINCIPAL_DASHBOARD.png"', shell=True)
print("Done!")
