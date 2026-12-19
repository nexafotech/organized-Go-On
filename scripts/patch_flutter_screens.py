import os

# 1. Patch splash_screen.dart
splash_path = os.path.join("mobile", "lib", "auth", "screens", "splash_screen.dart")
with open(splash_path, "r", encoding="utf-8") as f:
    text = f.read()

old_splash = """    ).then((_) {
      NotificationService().dispatchPendingDeepLink();
    });"""

new_splash = """    ).then((_) {
      NotificationService().setAppReadyForNavigation(true);
      NotificationService().dispatchPendingDeepLink();
    });"""

if old_splash in text:
    text = text.replace(old_splash, new_splash, 1)
    with open(splash_path, "w", encoding="utf-8") as f:
        f.write(text)
    print("Patched splash_screen.dart")

# 2. Patch login_screen.dart
login_path = os.path.join("mobile", "lib", "auth", "screens", "login_screen.dart")
with open(login_path, "r", encoding="utf-8") as f:
    l_text = f.read()

import_target = "import '../../services/auth_service.dart';"
import_replacement = """import '../../services/auth_service.dart';
import '../../services/notification_service.dart';"""

if import_target in l_text and "import '../../services/notification_service.dart';" not in l_text:
    l_text = l_text.replace(import_target, import_replacement, 1)

old_login_nav = """      if (user != null) {"""
new_login_nav = """      if (user != null) {
        NotificationService().setAppReadyForNavigation(true);
        NotificationService().dispatchPendingDeepLink();"""

if old_login_nav in l_text and "NotificationService().setAppReadyForNavigation(true);" not in l_text:
    l_text = l_text.replace(old_login_nav, new_login_nav, 1)

with open(login_path, "w", encoding="utf-8") as f:
    f.write(l_text)
print("Patched login_screen.dart")
