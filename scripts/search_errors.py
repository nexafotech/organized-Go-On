import os
for dirpath, _, filenames in os.walk('.'):
    if any(ign in dirpath for ign in ['node_modules', '.git', 'build', '.dart_tool']):
        continue
    for fn in filenames:
        p = os.path.join(dirpath, fn)
        try:
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                txt = fp.read()
                if 'unable to reach it' in txt.lower() or 'configured as a cloudflare tunnel' in txt.lower():
                    print('Match in:', p)
        except Exception:
            pass
