import os

# 1. Update mobile/test/app_version_sync_test.dart
test_path = os.path.join("mobile", "test", "app_version_sync_test.dart")
with open(test_path, "r", encoding="utf-8") as f:
    text = f.read()

# First change the mock update test values so it simulates going to 2.2.3 / 23
text = text.replace("'2.2.2'", "'2.2.3'")
text = text.replace("code: 22", "code: 23")
text = text.replace("v2.2.2", "v2.2.3")
text = text.replace("Build 22", "Build 23")

# Now change the baseline 2.2.1 -> 2.2.2 and 21 -> 22
text = text.replace("'2.2.1'", "'2.2.2'")
text = text.replace("v2.2.1", "v2.2.2")
text = text.replace("Build 21", "Build 22")
text = text.replace("code, 21", "code, 22")

with open(test_path, "w", encoding="utf-8") as f:
    f.write(text)
print("Updated app_version_sync_test.dart")

# 2. Update python tests
for p in [os.path.join("tests", "test_admin_app_updates.py"), os.path.join("tests", "test_apk_distribution_workflow.py")]:
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8") as f:
            t = f.read()
        t = t.replace('"2.2.1")', '"2.2.1", "2.2.2")')
        t = t.replace('"2.2.1"]', '"2.2.1", "2.2.2"]')
        with open(p, "w", encoding="utf-8") as f:
            f.write(t)
        print(f"Updated {p}")
