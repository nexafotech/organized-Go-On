with open('mobile/lib/core/theme/app_tokens.dart', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if any(k in l.lower() for k in ['primary', 'class appcolors', 'appcolors.dark', 'appcolors.light']):
        print(f'{i+1}: {l.strip().encode("ascii", "replace").decode("ascii")}')
