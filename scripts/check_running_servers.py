import socket
import psutil

print("Checking ports 8000, 8080, 5000, 3000, 8088:")
for port in [8000, 8080, 5000, 3000, 8088]:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    res = s.connect_ex(('127.0.0.1', port))
    s.close()
    print(f"Port {port}: {'OPEN' if res == 0 else 'CLOSED'}")

for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        cmdline = ' '.join(proc.info['cmdline'] or [])
        if 'python' in proc.info['name'].lower() and ('main.py' in cmdline or 'uvicorn' in cmdline or 'server' in cmdline):
            print(f"PID {proc.info['pid']}: {cmdline[:120]}")
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass
