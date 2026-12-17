import glob, os

for fpath in glob.glob('scripts/**/*.py', recursive=True):
    try:
        with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
            c = f.read()
            if '1457' in c or '1463' in c:
                print("Found in:", fpath)
    except:
        pass
