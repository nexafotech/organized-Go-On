import os

def find_keys(root_dir):
    matches = []
    try:
        for root, dirs, files in os.walk(root_dir):
            if any(ign in root.lower() for ign in ['node_modules', '.git', 'appdata\\local\\temp', 'windows', 'program files', '.quarantine']):
                continue
            for f in files:
                if f.endswith('.json'):
                    p = os.path.join(root, f)
                    try:
                        if os.path.getsize(p) < 50000:
                            with open(p, 'r', encoding='utf-8', errors='ignore') as fh:
                                c = fh.read(500)
                                if 'service_account' in c:
                                    matches.append(p)
                    except Exception:
                        pass
    except Exception:
        pass
    return matches

print('Searching E:\\originalam ...')
print('E:\\originalam:', find_keys('E:\\originalam'))
print('Searching E:\\ ...')
print('E:\\:', find_keys('E:\\'))
print('Searching C:\\Users\\rethi ...')
print('C:\\Users\\rethi:', find_keys('C:\\Users\\rethi'))
