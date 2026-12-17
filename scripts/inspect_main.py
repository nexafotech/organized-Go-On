with open('app/main.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if any(k in line for k in ['include_router', 'middleware', 'mount', 'admin', 'CORS', 'app =', 'route', 'get(', 'post(']):
        safe_line = line.strip().encode('ascii', errors='replace').decode('ascii')
        print(f"{i+1}: {safe_line[:100]}")
