with open('tests/test_super_admin_account_management.py', 'r', encoding='utf-8') as f:
    text = f.read()

for line in text.splitlines():
    if 'FAC' in line or 'employee_id' in line:
        print(line[:100])
