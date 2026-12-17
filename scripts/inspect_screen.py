import subprocess
import re

DEVICE_ID = '10BE3H02PL0007Y'

def main():
    res = subprocess.run(['adb', '-s', DEVICE_ID, 'exec-out', 'uiautomator', 'dump', '/dev/tty'], 
                         stdout=subprocess.PIPE, text=True, encoding='utf-8', errors='ignore')
    texts = re.findall(r'text="([^"]+)"', res.stdout)
    descs = re.findall(r'content-desc="([^"]+)"', res.stdout)
    print('Texts found:', texts)
    print('Content descs found:', descs)

if __name__ == '__main__':
    main()
