"""
Apply brand name capitalization consistency fixes across Go-On codebase.
Ensures official brand name is consistently capitalized as 'Go-On'
in all user-facing UI, messages, reports, headers, dialogs, and notifications,
while strictly preserving technical identifiers.
"""
import os

replacements = [
    # mobile/lib/widgets/common/server_unreachable_view.dart
    (
        "mobile/lib/widgets/common/server_unreachable_view.dart",
        [
            ("? \"We couldn't connect to go-On. Please try signing in again.\"",
             "? \"We couldn't connect to Go-On. Please try signing in again.\""),
            (": \"We're unable to connect to the go-On server right now. Please check your internet connection and try again.\";",
             ": \"We're unable to connect to the Go-On server right now. Please check your internet connection and try again.\";"),
            ("/// ServerConnectionFailureView \u2014 Authoritative go-On Server Unavailable Screen",
             "/// ServerConnectionFailureView \u2014 Authoritative Go-On Server Unavailable Screen"),
            ("// 4. USER-FRIENDLY DESCRIPTION (\"We couldn't connect to go-On. Please try signing in again.\")",
             "// 4. USER-FRIENDLY DESCRIPTION (\"We couldn't connect to Go-On. Please try signing in again.\")"),
        ]
    ),
    # mobile/lib/faculty/screens/faculty_dashboard_screen.dart
    (
        "mobile/lib/faculty/screens/faculty_dashboard_screen.dart",
        [
            ("message: errorText ?? \"We couldn't connect to go-On. Please try signing in again.\",",
             "message: errorText ?? \"We couldn't connect to Go-On. Please try signing in again.\",")
        ]
    ),
    # mobile/lib/services/app_version_service.dart
    (
        "mobile/lib/services/app_version_service.dart",
        [
            ("static const String fallbackAppName = 'go-On';",
             "static const String fallbackAppName = 'Go-On';"),
            ("'go-On Attendance v$_versionName (Build $_versionCode)'",
             "'Go-On Attendance v$_versionName (Build $_versionCode)'"),
            ("/// Detailed display format: \"go-On Attendance v2.1.8 (Build 18)\".",
             "/// Detailed display format: \"Go-On Attendance v2.1.8 (Build 18)\".")
        ]
    ),
    # mobile/lib/widgets/common/app_version_text.dart
    (
        "mobile/lib/widgets/common/app_version_text.dart",
        [
            ("/// Detailed settings format: \"go-On Attendance v2.1.8 (Build 18)\"",
             "/// Detailed settings format: \"Go-On Attendance v2.1.8 (Build 18)\"")
        ]
    ),
    # mobile/lib/services/notification_service.dart
    (
        "mobile/lib/services/notification_service.dart",
        [
            ("'A new go-On update (v) is available.'",
             "'A new Go-On update (v) is available.'")
        ]
    ),
    # mobile/lib/widgets/update/app_update_banner.dart
    (
        "mobile/lib/widgets/update/app_update_banner.dart",
        [
            ("'go-On is now running version $currentName.'",
             "'Go-On is now running version $currentName.'"),
            ("/// Aligns with the go-On warm cream & dark espresso visual identity.",
             "/// Aligns with the Go-On warm cream & dark espresso visual identity.")
        ]
    ),
    # mobile/lib/widgets/update/profile_update_card.dart
    (
        "mobile/lib/widgets/update/profile_update_card.dart",
        [
            ("'A new version of go-On is available with improvements and new features.'",
             "'A new version of Go-On is available with improvements and new features.'")
        ]
    ),
    # mobile/lib/faculty/screens/faculty_attendance_report_screen.dart
    (
        "mobile/lib/faculty/screens/faculty_attendance_report_screen.dart",
        [
            ("return 'go-on_attendance_${classNameClean}_${subjectPart}_${fromStr}_to_${toStr}.$extension';",
             "return 'Go-On_attendance_${classNameClean}_${subjectPart}_${fromStr}_to_${toStr}.$extension';")
        ]
    ),
    # mobile/lib/hod/screens/hod_dashboard_screen.dart
    (
        "mobile/lib/hod/screens/hod_dashboard_screen.dart",
        [
            ("final fileName = 'go-On_${type}_report_$dateStr.$ext';",
             "final fileName = 'Go-On_${type}_report_$dateStr.$ext';"),
            ("final fileName = 'go-On_Department_Students_${scopeLabel}_$todayStr.$ext';",
             "final fileName = 'Go-On_Department_Students_${scopeLabel}_$todayStr.$ext';"),
            ("final fileName = 'go-On_Department_Attendance_$dateLabel.$ext';",
             "final fileName = 'Go-On_Department_Attendance_$dateLabel.$ext';"),
            ("final fileName = 'go-On_Faculty_Substitutions_$todayStr.$ext';",
             "final fileName = 'Go-On_Faculty_Substitutions_$todayStr.$ext';")
        ]
    ),
    # mobile/lib/principal/screens/principal_dashboard_screen.dart
    (
        "mobile/lib/principal/screens/principal_dashboard_screen.dart",
        [
            ("final fileName = \"go-On_custom_attendance_${dateTag}.$ext\";",
             "final fileName = \"Go-On_custom_attendance_${dateTag}.$ext\";"),
            ("final fileName = 'go-On_${type}_report_${dateStr ?? DateTime.now().toIso8601String().substring(0, 10)}.$ext';",
             "final fileName = 'Go-On_${type}_report_${dateStr ?? DateTime.now().toIso8601String().substring(0, 10)}.$ext';")
        ]
    ),
    # mobile/lib/utils/timezone_utils.dart
    (
        "mobile/lib/utils/timezone_utils.dart",
        [
            ("/// Authoritative Timezone and Relative Time Utilities for go-On Mobile.",
             "/// Authoritative Timezone and Relative Time Utilities for Go-On Mobile."),
            ("/// treated as UTC because all go-On backend timestamps are stored in UTC.",
             "/// treated as UTC because all Go-On backend timestamps are stored in UTC.")
        ]
    ),
    # app/templates/admin_panel.html
    (
        "app/templates/admin_panel.html",
        [
            ("<i class=\"fa-solid fa-rocket text-primary mr-2\"></i> Publish a New go-On App Update",
             "<i class=\"fa-solid fa-rocket text-primary mr-2\"></i> Publish a New Go-On App Update")
        ]
    ),
    # app/static/js/admin_app.js
    (
        "app/static/js/admin_app.js",
        [
            ("go-On Android App v${escapeHtml(active.version_name)}",
             "Go-On Android App v${escapeHtml(active.version_name)}"),
            ("go-On Android App Release v${insp.version_name || '2.2.2'}",
             "Go-On Android App Release v${insp.version_name || '2.2.2'}")
        ]
    ),
    # app/services/app_update_service.py
    (
        "app/services/app_update_service.py",
        [
            ("title = \"A new go-On update is ready\" if not release.is_mandatory else f\"Critical go-On update required\"",
             "title = \"A new Go-On update is ready\" if not release.is_mandatory else f\"Critical Go-On update required\""),
            ("f\"go-On version {release.version_name} is available. Update now to get the latest improvements and features.\"",
             "f\"Go-On version {release.version_name} is available. Update now to get the latest improvements and features.\""),
            ("else f\"go-On version {release.version_name} is required to continue using the application. Tap to install the latest release.\"",
             "else f\"Go-On version {release.version_name} is required to continue using the application. Tap to install the latest release.\"")
        ]
    ),
    # app/services/admin_export_service.py
    (
        "app/services/admin_export_service.py",
        [
            ("go-On Attendance System", "Go-On Attendance System"),
            ("\"Institutional System\": \"go-On College Attendance System\"",
             "\"Institutional System\": \"Go-On College Attendance System\""),
            ("title=\"go-On Super Admin", "title=\"Go-On Super Admin")
        ]
    ),
    # app/services/hod_export_service.py
    (
        "app/services/hod_export_service.py",
        [
            ("go-On Attendance Report", "Go-On Attendance Report"),
            ("go-On Detailed Attendance Logs", "Go-On Detailed Attendance Logs"),
            ("go-On Faculty Substitution History", "Go-On Faculty Substitution History"),
            ("go-On Student List", "Go-On Student List")
        ]
    ),
    # app/services/principal_export_service.py
    (
        "app/services/principal_export_service.py",
        [
            ("go-On College Attendance Summary", "Go-On College Attendance Summary"),
            ("go-On Detailed Student Attendance Logs", "Go-On Detailed Student Attendance Logs"),
            ("go-On College Attendance Report", "Go-On College Attendance Report"),
            ("go-On Department Performance & Oversight Summary", "Go-On Department Performance & Oversight Summary"),
            ("go-On Custom Attendance Report", "Go-On Custom Attendance Report"),
            ("go-On Detailed Attendance Logs", "Go-On Detailed Attendance Logs")
        ]
    ),
    # app/api/hod.py
    (
        "app/api/hod.py",
        [
            ("filename = f\"go-On_", "filename = f\"Go-On_")
        ]
    )
]

total_modifications = 0
for filepath, target_replacements in replacements:
    if not os.path.exists(filepath):
        print(f"Skipping non-existent: {filepath}")
        continue
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    modified = content
    file_changes = 0
    for target, replacement in target_replacements:
        count = modified.count(target)
        if count > 0:
            modified = modified.replace(target, replacement)
            file_changes += count
            print(f"[{filepath}] Replaced {count} occurrence(s) of '{target[:40]}...'")
        else:
            print(f"[{filepath}] WARNING: Target not found: '{target[:40]}...'")

    if file_changes > 0:
        with open(filepath, "w", encoding="utf-8", newline="") as f:
            f.write(modified)
        total_modifications += file_changes
        print(f"Saved {filepath} with {file_changes} modifications.")

print(f"\nTotal replacements applied across all files: {total_modifications}")
