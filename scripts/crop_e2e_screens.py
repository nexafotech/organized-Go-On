import os
from PIL import Image

AFTER_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_screens_after"
CROPS_AFTER = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\crops_after"

e2e_crops = [
    ("e2e_hod_timetable_active.png", "e2e_hod_tt_crop.png", (30, 200, 1050, 1000)),
    ("e2e_hod_substitution_sheet_active.png", "e2e_hod_sub_crop.png", (30, 200, 1050, 1400)),
    ("e2e_prin_attendance_active.png", "e2e_prin_att_crop.png", (30, 200, 1050, 1200)),
    ("e2e_prin_reports_active.png", "e2e_prin_rep_crop.png", (30, 400, 1050, 1400)),
]

for src, dst, box in e2e_crops:
    p = os.path.join(AFTER_DIR, src)
    if os.path.exists(p):
        img = Image.open(p)
        c = img.crop(box)
        out = os.path.join(CROPS_AFTER, dst)
        c.save(out)
        print(f"Saved E2E crop: {dst} size: {c.size}")
