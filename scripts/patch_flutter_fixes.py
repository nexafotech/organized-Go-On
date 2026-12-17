import re

# 1. interactive_attendance_overview_card.dart
card_path = r"mobile/lib/widgets/attendance/interactive_attendance_overview_card.dart"
with open(card_path, "r", encoding="utf-8") as f:
    card_content = f.read()

target1 = """                  Text(
                    '${data.dayNumber}',
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: isSelected ? FontWeight.w900 : FontWeight.w800,
                    color: textColor,
                  ),
                ],"""

replacement1 = """                  Text(
                    '${data.dayNumber}',
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: isSelected ? FontWeight.w900 : FontWeight.w800,
                      color: textColor,
                    ),
                  ),
                ],"""

# Normalizing newlines for replacement
if target1.replace("\r\n", "\n") in card_content.replace("\r\n", "\n"):
    card_content = card_content.replace("\r\n", "\n").replace(target1.replace("\r\n", "\n"), replacement1.replace("\r\n", "\n"))
    with open(card_path, "w", encoding="utf-8") as f:
        f.write(card_content)
    print("Patched interactive_attendance_overview_card.dart successfully")
else:
    print("Could not find target1 in interactive_attendance_overview_card.dart")

# 2. holiday_service.dart
service_path = r"mobile/lib/services/holiday_service.dart"
with open(service_path, "r", encoding="utf-8") as f:
    service_content = f.read()

service_content = service_content.replace(
    "_apiClient.post('/api/v1/holidays', payload)",
    "_apiClient.post('/api/v1/holidays', body: payload)"
)
service_content = service_content.replace(
    "_apiClient.post('/api/v1/holidays/$holidayId/cancel', {",
    "_apiClient.post('/api/v1/holidays/$holidayId/cancel', body: {"
)

with open(service_path, "w", encoding="utf-8") as f:
    f.write(service_content)
print("Patched holiday_service.dart successfully")

# 3. holiday_management_sheet.dart
sheet_path = r"mobile/lib/widgets/holiday/holiday_management_sheet.dart"
with open(sheet_path, "r", encoding="utf-8") as f:
    sheet_content = f.read()

# Add import
sheet_content = sheet_content.replace(
    "import '../../services/auth_service.dart';",
    "import '../../services/auth_service.dart';\nimport '../../core/storage/app_preferences.dart';"
)
sheet_content = sheet_content.replace(
    "_currentUser = await _authService.getCachedUser();",
    "_currentUser = _authService.currentUser ?? await AppPreferencesService().getCachedUser();"
)
sheet_content = sheet_content.replace(
    "h.cancellation_reason",
    "h.cancellationReason"
)

with open(sheet_path, "w", encoding="utf-8") as f:
    f.write(sheet_content)
print("Patched holiday_management_sheet.dart successfully")
