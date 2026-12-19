import glob

for p in glob.glob('app/schemas/*.py'):
    with open(p, 'r', encoding='utf-8') as f:
        content = f.read()
        for name in ['FacultyCreate', 'StudentCreate']:
            if f'class {name}' in content:
                print(f"{p}: has {name}")
                idx = content.find(f'class {name}')
                print(content[idx:idx+600])
