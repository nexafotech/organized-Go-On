from PIL import Image

im = Image.open(r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\debug_admin_dashboard_loaded.png")
print("Size:", im.size)

# Crop the top-right header where the icons are
# Header height is about 60px
crop = im.crop((700, 0, 1280, 60))
crop.save(r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\crop_header_icons.png")
print("Saved cropped header icons")
