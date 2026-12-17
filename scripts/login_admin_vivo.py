import subprocess
import time
import sqlite3

DEVICE_ID = '10BE3H02PL0007Y'

def run_adb(args):
    cmd = ['adb', '-s', DEVICE_ID] + args
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    return res.stdout.strip()

def tap(x, y):
    run_adb(['shell', 'input', 'tap', str(x), str(y)])
    time.sleep(0.5)

def type_text(txt):
    run_adb(['shell', 'input', 'text', txt])
    time.sleep(0.5)

def main():
    conn = sqlite3.connect('attendance_system.db')
    cur = conn.cursor()
    cur.execute("SELECT username, role, is_active FROM users WHERE role IN ('admin', 'super_admin')")
    users = cur.fetchall()
    print("Found admin users:", users)

    # Tap username field
    tap(540, 1391)
    # Clear any old text
    run_adb(['shell', 'input', 'keyevent', 'KEYCODE_MOVE_END'])
    for _ in range(30):
        run_adb(['shell', 'input', 'keyevent', '67']) # Backspace
    type_text('admin')
    
    # Tap password field
    tap(540, 1570)
    run_adb(['shell', 'input', 'keyevent', 'KEYCODE_MOVE_END'])
    for _ in range(30):
        run_adb(['shell', 'input', 'keyevent', '67'])
    type_text('Admin@123')
    
    # Tap Sign In
    time.sleep(0.5)
    tap(540, 1854)
    print("Tapped Sign In with admin / Admin@123")
    time.sleep(4)

if __name__ == '__main__':
    main()
