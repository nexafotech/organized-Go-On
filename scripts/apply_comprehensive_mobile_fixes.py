import os
import re

def apply_fixes():
    print("=== APPLYING COMPREHENSIVE MOBILE-FIRST UI/UX FIXES ===")

    # 1. Fix Audit Trail Dialog in Principal Dashboard
    prin_path = "mobile/lib/principal/screens/principal_dashboard_screen.dart"
    with open(prin_path, "r", encoding="utf-8") as f:
        prin_content = f.read()

    old_target = """showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Activity Audit Trail'),
        content: SizedBox(
          width: 500,
          height: 400,"""
    new_target = """showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Activity Audit Trail'),
        content: Container(
          constraints: const BoxConstraints(maxWidth: 500),
          width: double.maxFinite,
          height: 400,"""
    if old_target in prin_content:
        prin_content = prin_content.replace(old_target, new_target)
        print("  [FIXED] Principal Audit Trail dialog fixed to responsive BoxConstraints")
    else:
        # Regex replacement in case of spacing variation
        prin_content = re.sub(
            r"showDialog\(\s*context:\s*context,\s*builder:\s*\(ctx\)\s*=>\s*AlertDialog\(\s*title:\s*const Text\('Activity Audit Trail'\),\s*content:\s*SizedBox\(\s*width:\s*500,\s*height:\s*400,",
            new_target,
            prin_content
        )
        print("  [REGEX FIXED] Principal Audit Trail dialog")

    # Fix small badge font sizes in principal_dashboard_screen.dart
    prin_content = prin_content.replace("fontSize: 9,\n                            fontWeight: FontWeight.w800,", "fontSize: 10.5,\n                            fontWeight: FontWeight.w800,")
    prin_content = prin_content.replace("fontSize: 9,\n                                                    fontWeight: FontWeight.bold,", "fontSize: 10.5,\n                                                    fontWeight: FontWeight.bold,")

    with open(prin_path, "w", encoding="utf-8") as f:
        f.write(prin_content)

    # 2. Fix Holiday Management Dialog in holiday_management_sheet.dart
    hol_path = "mobile/lib/widgets/holiday/holiday_management_sheet.dart"
    with open(hol_path, "r", encoding="utf-8") as f:
        hol_content = f.read()
    old_hol = """    return Dialog(
      backgroundColor: colors.surface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      child: Container(
        width: 580,"""
    new_hol = """    return Dialog(
      backgroundColor: colors.surface,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      child: Container(
        constraints: const BoxConstraints(maxWidth: 580),
        width: double.infinity,"""
    if old_hol in hol_content:
        hol_content = hol_content.replace(old_hol, new_hol)
        print("  [FIXED] Holiday Management Sheet dialog fixed to responsive BoxConstraints")
    else:
        hol_content = re.sub(
            r"return Dialog\(\s*backgroundColor:\s*colors\.surface,\s*shape:\s*RoundedRectangleBorder\(borderRadius:\s*BorderRadius\.circular\(24\)\),\s*child:\s*Container\(\s*width:\s*580,",
            new_hol,
            hol_content
        )
        print("  [REGEX FIXED] Holiday Management Sheet dialog")
    with open(hol_path, "w", encoding="utf-8") as f:
        f.write(hol_content)

    # 3. Fix Attendance Gauge font size
    gauge_path = "mobile/lib/widgets/attendance/attendance_gauge.dart"
    with open(gauge_path, "r", encoding="utf-8") as f:
        gauge_content = f.read()
    gauge_content = gauge_content.replace("fontSize: 9.0,", "fontSize: 10.5,")
    with open(gauge_path, "w", encoding="utf-8") as f:
        f.write(gauge_content)
    print("  [FIXED] Attendance Gauge ATTENDANCE label font size upgraded to 10.5sp")

    # 4. Fix HOD Dashboard badge font sizes
    hod_path = "mobile/lib/hod/screens/hod_dashboard_screen.dart"
    with open(hod_path, "r", encoding="utf-8") as f:
        hod_content = f.read()
    hod_content = hod_content.replace("fontSize: 9, fontWeight: FontWeight.bold", "fontSize: 10.5, fontWeight: FontWeight.bold")
    hod_content = hod_content.replace("fontSize: 9, color: Colors.white", "fontSize: 10.5, color: Colors.white")
    with open(hod_path, "w", encoding="utf-8") as f:
        f.write(hod_content)
    print("  [FIXED] HOD Dashboard small badges upgraded to 10.5sp")

    # 5. Fix Faculty Class Advisor attendance badge font size
    adv_path = "mobile/lib/faculty/screens/faculty_class_advisor_screen.dart"
    with open(adv_path, "r", encoding="utf-8") as f:
        adv_content = f.read()
    adv_content = adv_content.replace("fontSize: 9,\n                                      fontWeight: FontWeight.bold,", "fontSize: 10.5,\n                                      fontWeight: FontWeight.bold,")
    with open(adv_path, "w", encoding="utf-8") as f:
        f.write(adv_content)
    print("  [FIXED] Class Advisor student dailyResult badge upgraded to 10.5sp")

    # 6. Fix Student Attendance Report milestone labels font size
    rep_path = "mobile/lib/student/screens/student_attendance_report_screen.dart"
    with open(rep_path, "r", encoding="utf-8") as f:
        rep_content = f.read()
    rep_content = rep_content.replace("fontSize: 9.5,", "fontSize: 10.5,")
    with open(rep_path, "w", encoding="utf-8") as f:
        f.write(rep_content)
    print("  [FIXED] Student Attendance Report milestones upgraded to 10.5sp")

    # 7. Fix Attendance Legend font size
    leg_path = "mobile/lib/widgets/attendance/attendance_legend.dart"
    with open(leg_path, "r", encoding="utf-8") as f:
        leg_content = f.read()
    leg_content = leg_content.replace("fontSize: 9.5,", "fontSize: 10.5,")
    with open(leg_path, "w", encoding="utf-8") as f:
        f.write(leg_content)
    print("  [FIXED] Attendance Legend font size upgraded to 10.5sp")

    # 8. Fix Full Day Breakdown font size
    fdb_path = "mobile/lib/widgets/attendance/full_day_breakdown_card.dart"
    with open(fdb_path, "r", encoding="utf-8") as f:
        fdb_content = f.read()
    fdb_content = fdb_content.replace("fontSize: 9.5,", "fontSize: 10.5,")
    with open(fdb_path, "w", encoding="utf-8") as f:
        f.write(fdb_content)
    print("  [FIXED] Full Day Breakdown card font size upgraded to 10.5sp")

    # 9. Fix HOD Notifications Sheet tiny font size
    hns_path = "mobile/lib/hod/screens/hod_notifications_sheet.dart"
    with open(hns_path, "r", encoding="utf-8") as f:
        hns_content = f.read()
    hns_content = hns_content.replace("fontSize: 8.5,", "fontSize: 10.0,")
    with open(hns_path, "w", encoding="utf-8") as f:
        f.write(hns_content)
    print("  [FIXED] HOD Notifications Sheet timestamp font size upgraded to 10.0sp")

    # 10. Bump Version in pubspec.yaml to 2.2.7+27
    pub_path = "mobile/pubspec.yaml"
    with open(pub_path, "r", encoding="utf-8") as f:
        pub_content = f.read()
    pub_content = re.sub(r"version:\s*2\.2\.6\+26", "version: 2.2.7+27", pub_content)
    with open(pub_path, "w", encoding="utf-8") as f:
        f.write(pub_content)
    print("  [BUMPED] mobile/pubspec.yaml -> version: 2.2.7+27")

    # 11. Update AppVersionService in mobile/lib/services/app_version_service.dart
    ver_path = "mobile/lib/services/app_version_service.dart"
    with open(ver_path, "r", encoding="utf-8") as f:
        ver_content = f.read()
    ver_content = ver_content.replace("static const String fallbackVersionName = '2.2.6';", "static const String fallbackVersionName = '2.2.7';")
    ver_content = ver_content.replace("static const int fallbackVersionCode = 26;", "static const int fallbackVersionCode = 27;")
    with open(ver_path, "w", encoding="utf-8") as f:
        f.write(ver_content)
    print("  [UPDATED] AppVersionService -> fallbackVersionName = '2.2.7', versionCode = 27")

    print("\n=== ALL MOBILE-FIRST FIXES APPLIED SUCCESSFULLY ===")

if __name__ == "__main__":
    apply_fixes()
