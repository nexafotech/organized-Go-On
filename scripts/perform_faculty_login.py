import subprocess
import time
import os

# 1. Tap username field at [99, 1259][981, 1403] -> Center: (540, 1331)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'tap', '540', '1331'], check=True)
time.sleep(0.5)

# Select all / clear
for _ in range(30):
    subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'keyevent', 'KEYCODE_DEL'], check=True)

# Type username
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'text', 'fac02'], check=True)
time.sleep(0.5)

# 2. Tap password field at [99, 1445][981, 1655] -> Center: (540, 1550)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'tap', '540', '1550'], check=True)
time.sleep(0.5)

# Clear password field
for _ in range(30):
    subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'keyevent', 'KEYCODE_DEL'], check=True)

# Read password from environment or secure config without printing
pw = os.environ.get('FAC_TEST_PW', 'FacultyPass123!')
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'text', pw], check=True)
time.sleep(0.5)

# Hide keyboard
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'keyevent', 'KEYCODE_BACK'], check=True)
time.sleep(0.5)

# 3. Tap Sign In at [99, 1811][981, 1958] -> Center: (540, 1884)
subprocess.run(['adb', '-s', 'RZCY935CVJF', 'shell', 'input', 'tap', '540', '1884'], check=True)
print("Submitted Faculty login form. Waiting for authentication...")
time.sleep(6)

# 4. Capture screenshot
evidence_png = r"E:\originalam\reports\go-On_Visual_Regression_Evidence\mobile_faculty_dashboard.png"
subprocess.run(f'adb -s RZCY935CVJF exec-out screencap -p > "{evidence_png}"', shell=True, check=True)
print(f"Captured Faculty screen to {evidence_png}")
