import glob

for p in glob.glob('tests/**/*.py', recursive=True):
    with open(p, 'r', encoding='utf-8') as f:
        text = f.read()
        if 'generate_faculty_id' in text or 'auto_id' in text or 'FAC0' in text:
            for l in text.splitlines():
                if 'FAC0' in l or 'auto_id' in l:
                    print(f"{p}: {l.strip()[:100]}")
