with open("mobile/lib/core/services/automation_service.dart", "r", encoding="utf-8") as f:
    content = f.read()

old_code = """      } else if (action == 'OPEN_FEATURE') {
        final feat = data['feature']?.toString();
        AutomationBridge.featureNotifier.value = feat;
      }"""

new_code = """      } else if (action == 'OPEN_FEATURE') {
        final feat = data['feature']?.toString();
        AutomationBridge.featureNotifier.value = null;
        AutomationBridge.featureNotifier.value = feat;
      }"""

assert old_code in content, "old_code not found in automation_service.dart"
content = content.replace(old_code, new_code)

with open("mobile/lib/core/services/automation_service.dart", "w", encoding="utf-8") as f:
    f.write(content)

print("Patched automation_service.dart")
