import os
from PIL import Image

sc_dir = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_screens"
crop_dir = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\crops"
os.makedirs(crop_dir, exist_ok=True)

targets = [
    ("hod_light_tab0_overview.png", "hod_ov_header", (0, 0, 1080, 600)),
    ("hod_light_tab0_overview.png", "hod_ov_teaching", (0, 580, 1080, 1320)),
    ("hod_light_tab0_overview.png", "hod_ov_unmarked", (0, 1300, 1080, 1850)),
    ("hod_light_tab0_overview.png", "hod_ov_summary", (0, 1830, 1080, 2340)),
    ("hod_light_tab2_timetable.png", "hod_tt_header", (0, 0, 1080, 700)),
    ("hod_light_tab2_timetable.png", "hod_tt_cards", (0, 680, 1080, 1600)),
    ("hod_light_tab3_substitute.png", "hod_sub_cards", (0, 200, 1080, 1200)),
    ("prin_light_tab0_overview.png", "prin_ov_header", (0, 0, 1080, 500)),
    ("prin_light_tab0_overview.png", "prin_ov_kpis", (0, 480, 1080, 1200)),
    ("prin_light_tab0_overview.png", "prin_ov_depts", (0, 1180, 1080, 2000)),
    ("prin_light_tab2_attendance.png", "prin_att_filters", (0, 350, 1080, 1100)),
    ("prin_light_tab3_reports.png", "prin_rep_options", (0, 350, 1080, 1200)),
]

for src, name, box in targets:
    p = os.path.join(sc_dir, src)
    if os.path.exists(p):
        im = Image.open(p)
        cropped = im.crop(box)
        out_path = os.path.join(crop_dir, f"{name}.png")
        cropped.save(out_path)
        print(f"Saved crop: {name}.png (size: {cropped.size})")

print("All crops saved.")
