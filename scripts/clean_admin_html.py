with open('app/templates/admin_panel.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
skip = False
for line in lines:
    if 'id="adminUsername"' in line and 'value="admin"' in line:
        line = '                        <input type="text" id="adminUsername" class="form-control" placeholder="Enter administrator username" value="" required autocomplete="username" style="background: #0b1120; border: 1px solid #334155; color: #f8fafc; padding: 10px 14px; border-radius: 8px; width: 100%;">\n'
    if 'id="adminPassword"' in line and 'value="AdminPass123!"' in line:
        line = '                        <input type="password" id="adminPassword" class="form-control" placeholder="Password" value="" required autocomplete="current-password" style="background: #0b1120; border: 1px solid #334155; color: #f8fafc; padding: 10px 14px; border-radius: 8px; width: 100%;">\n'
    if 'onclick="prefillAdminCreds()"' in line:
        # Don't include this button or the surrounding container div
        skip = True
        continue
    if skip and ('</div>' in line or '</form>' in line):
        skip = False
        continue
    if not skip:
        new_lines.append(line)

with open('app/templates/admin_panel.html', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("Updated app/templates/admin_panel.html successfully!")
