import os
from PIL import Image

BEFORE_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_screens"
AFTER_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_screens_after"
CROPS_AFTER_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\crops_after"
os.makedirs(CROPS_AFTER_DIR, exist_ok=True)

# Crops definitions (left, top, right, bottom)
# Total screen resolution: 1080 x 2340
crops = [
    # Principal Light Overview Header & TabBar
    ("prin_light_tab0_overview.png", "prin_light_ov_header.png", (0, 70, 1080, 500)),
    # Principal Light Overview KPI Row
    ("prin_light_tab0_overview.png", "prin_light_ov_kpis.png", (30, 480, 1050, 1000)),
    # Principal Light Attendance Filters & Metrics
    ("prin_light_tab2_attendance.png", "prin_light_att_filters.png", (30, 360, 1050, 1400)),
    # Principal Light Reports Export Buttons
    ("prin_light_tab3_reports.png", "prin_light_rep_options.png", (30, 700, 1050, 1500)),
    
    # Principal Dark Overview
    ("prin_dark_tab0_overview.png", "prin_dark_ov_header.png", (0, 70, 1080, 500)),
    ("prin_dark_tab0_overview.png", "prin_dark_ov_kpis.png", (30, 480, 1050, 1000)),
    ("prin_dark_tab2_attendance.png", "prin_dark_att_filters.png", (30, 360, 1050, 1400)),

    # HOD Light Overview Header
    ("hod_light_tab0_overview.png", "hod_light_ov_header.png", (0, 70, 1080, 550)),
    # HOD Light Teaching Section & Metrics
    ("hod_light_tab0_overview.png", "hod_light_ov_teaching.png", (30, 500, 1050, 1100)),
    # HOD Light Timetable Header & Day selector
    ("hod_light_tab2_timetable.png", "hod_light_tt_header.png", (30, 200, 1050, 800)),
    # HOD Light Substitution Cards
    ("hod_light_tab3_substitute.png", "hod_light_sub_cards.png", (30, 200, 1050, 1200)),
    
    # HOD Dark Overview Header & Cards
    ("hod_dark_tab0_overview.png", "hod_dark_ov_header.png", (0, 70, 1080, 550)),
    ("hod_dark_tab0_overview.png", "hod_dark_ov_teaching.png", (30, 500, 1050, 1100)),
    ("hod_dark_tab2_timetable.png", "hod_dark_tt_header.png", (30, 200, 1050, 800)),
    ("hod_dark_tab3_substitute.png", "hod_dark_sub_cards.png", (30, 200, 1050, 1200)),
]

for src_name, crop_name, box in crops:
    src_path = os.path.join(AFTER_DIR, src_name)
    if os.path.exists(src_path):
        img = Image.open(src_path)
        crop_img = img.crop(box)
        out_path = os.path.join(CROPS_AFTER_DIR, crop_name)
        crop_img.save(out_path)
        print(f"Saved crop: {crop_name} {box} ({os.path.getsize(out_path)} bytes)")
    else:
        print(f"Source missing: {src_name}")
