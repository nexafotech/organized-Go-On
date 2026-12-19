for path in ['app/api/admin_web.py', 'app/api/admin_export.py']:
    with open(path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    print(f"=== {path} ({len(lines)} lines) ===")
    for i, line in enumerate(lines[:40]):
        safe_line = line.strip().encode('ascii', errors='replace').decode('ascii')
        print(f"{i+1}: {safe_line[:100]}")
