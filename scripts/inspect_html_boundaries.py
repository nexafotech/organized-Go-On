with open('app/templates/admin_panel.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f"Total lines in admin_panel.html: {len(lines)}")
# Find line number of </aside>
for idx, line in enumerate(lines):
    if '</aside>' in line:
        print(f"aside ends at line {idx+1}")
    if '</header>' in line:
        print(f"header ends at line {idx+1}")
    if 'id="tab-students"' in line:
        print(f"tab-students begins at line {idx+1}")
