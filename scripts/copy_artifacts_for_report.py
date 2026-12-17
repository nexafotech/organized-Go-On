import os
import shutil

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
AFTER_DIR = os.path.join(ARTIFACT_DIR, "audit_screens_after")

files_to_copy = [
    "prin_light_tab0_overview.png",
    "prin_dark_tab0_overview.png",
    "prin_light_tab2_attendance.png",
    "prin_light_tab3_reports.png",
    "hod_light_tab0_overview.png",
    "hod_dark_tab0_overview.png",
    "hod_light_tab2_timetable.png",
    "hod_light_tab3_substitute.png",
    "hod_light_sheet_substitution.png",
    "e2e_hod_timetable_active.png",
    "e2e_hod_substitution_sheet_active.png",
    "e2e_prin_attendance_active.png",
    "e2e_prin_reports_active.png",
]

for f in files_to_copy:
    src = os.path.join(AFTER_DIR, f)
    dst = os.path.join(ARTIFACT_DIR, f)
    if os.path.exists(src):
        shutil.copy2(src, dst)
        print(f"Copied to artifact dir: {f}")
    else:
        print(f"Not found: {src}")
