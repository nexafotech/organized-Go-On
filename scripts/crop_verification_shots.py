from PIL import Image
import os

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

# Desktop
desk = Image.open(os.path.join(ARTIFACT_DIR, "hod_reports_desktop_full.png"))
w, h = desk.size

# Let's crop from y=800 to y=2600 in chunks to see where the reports section is
crop1 = desk.crop((0, 600, w, 1800))
crop1.save(os.path.join(ARTIFACT_DIR, "hod_reports_desktop_crop_top.png"))

crop2 = desk.crop((0, 1600, w, min(2600, h)))
crop2.save(os.path.join(ARTIFACT_DIR, "hod_reports_desktop_crop_bottom.png"))

# Mobile
mob = Image.open(os.path.join(ARTIFACT_DIR, "hod_reports_mobile_view.png"))
mw, mh = mob.size
mob_crop = mob.crop((0, 600, mw, min(2200, mh)))
mob_crop.save(os.path.join(ARTIFACT_DIR, "hod_reports_mobile_crop.png"))

print("Cropped screenshots saved!")
