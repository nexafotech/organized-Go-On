# 1. Update app_version_sync_test.dart
with open('mobile/test/app_version_sync_test.dart', 'r', encoding='utf-8') as f:
    content = f.read()

content = content.replace('2.2.10', '2.2.11')
with open('mobile/test/app_version_sync_test.dart', 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated app_version_sync_test.dart')

# 2. Update login_screen.dart imports and signature
with open('mobile/lib/auth/screens/login_screen.dart', 'r', encoding='utf-8') as f:
    login = f.read()

if "import '../../models/user_model.dart';" not in login:
    login = "import '../../models/user_model.dart';\n" + login
    with open('mobile/lib/auth/screens/login_screen.dart', 'w', encoding='utf-8') as f:
        f.write(login)
    print('Added user_model.dart import to login_screen.dart')
else:
    print('Import already present')
