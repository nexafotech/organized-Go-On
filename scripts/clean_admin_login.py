import subprocess
import time

DEVICE_ID = '10BE3H02PL0007Y'

def run_adb(args):
    cmd = ['adb', '-s', DEVICE_ID] + args
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    return res.stdout.strip()

def tap(x, y):
    run_adb(['shell', 'input', 'tap', str(x), str(y)])
    time.sleep(0.5)

def main():
    # Hide keyboard
    run_adb(['shell', 'input', 'keyevent', '111'])
    time.sleep(0.5)
    
    # Tap Username
    tap(540, 1391)
    # Select all and delete
    run_adb(['shell', 'input', 'keyevent', '--longpress', 'KEYCODE_MOVE_END'])
    for _ in range(50):
        run_adb(['shell', 'input', 'keyevent', '67'])
    run_adb(['shell', 'input', 'text', 'admin'])
    
    # Tap Password
    tap(540, 1570)
    for _ in range(50):
        run_adb(['shell', 'input', 'keyevent', '67'])
    run_adb(['shell', 'input', 'text', 'AdminPass123'])
    run_adb(['shell', 'input', 'text', r'\!'])
    
    # Hide keyboard so it doesn't intercept or shift
    run_adb(['shell', 'input', 'keyevent', '111'])
    time.sleep(1)
    
    # Now dump screen to locate exact Sign In button bounds
    res = subprocess.run(['adb', '-s', DEVICE_ID, 'exec-out', 'uiautomator', 'dump', '/dev/tty'],
                         stdout=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    for node in res.stdout.split('<node'):
        if 'Sign In' in node and 'Button' in node:
            print("Sign In node:", node)
            import re
            m = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', node)
            if m:
                x1, y1, x2, y2 = map(int, m.groups())
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                print(f"Tapping Sign In at ({cx}, {cy})")
                tap(cx, cy)
                break
    
    time.sleep(4)

if __name__ == '__main__':
    main()
