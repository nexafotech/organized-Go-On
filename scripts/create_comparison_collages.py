import os
from PIL import Image, ImageDraw, ImageFont

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
BEFORE_CROPS = os.path.join(ARTIFACT_DIR, "crops")
AFTER_CROPS = os.path.join(ARTIFACT_DIR, "crops_after")

def create_pair(title, before_img_path, after_img_path, out_path):
    if not os.path.exists(before_img_path) or not os.path.exists(after_img_path):
        print(f"Skipping {title}: missing source")
        return
    
    b_img = Image.open(before_img_path).convert("RGB")
    a_img = Image.open(after_img_path).convert("RGB")
    
    # Scale to match height
    target_h = 700
    b_w = int(b_img.width * (target_h / b_img.height))
    a_w = int(a_img.width * (target_h / a_img.height))
    
    b_resized = b_img.resize((b_w, target_h), Image.Resampling.LANCZOS)
    a_resized = a_img.resize((a_w, target_h), Image.Resampling.LANCZOS)
    
    header_h = 80
    total_w = b_w + a_w + 30
    total_h = target_h + header_h + 40
    
    canvas = Image.new("RGB", (total_w, total_h), (25, 26, 31))
    draw = ImageDraw.Draw(canvas)
    
    # Draw title
    draw.text((20, 20), title, fill=(255, 255, 255))
    draw.text((20, header_h - 20), "[BEFORE: Visual Glitches & Wasted Space]", fill=(240, 90, 90))
    draw.text((b_w + 30, header_h - 20), "[AFTER: Compact, Aligned & Token-Compliant]", fill=(90, 220, 120))
    
    # Paste images
    canvas.paste(b_resized, (10, header_h))
    canvas.paste(a_resized, (b_w + 20, header_h))
    
    canvas.save(out_path)
    print(f"Saved comparison: {os.path.basename(out_path)} ({canvas.size})")

pairs = [
    ("Principal Overview Header & TabBar (Reduced 203px -> 46px)", 
     os.path.join(BEFORE_CROPS, "prin_ov_header.png"), 
     os.path.join(AFTER_CROPS, "prin_light_ov_header.png"), 
     os.path.join(ARTIFACT_DIR, "compare_prin_header.png")),
     
    ("Principal Attendance Filter Stack (Compacted & Aligned)", 
     os.path.join(BEFORE_CROPS, "prin_att_filters.png"), 
     os.path.join(AFTER_CROPS, "prin_light_att_filters.png"), 
     os.path.join(ARTIFACT_DIR, "compare_prin_attendance.png")),
     
    ("HOD Substitution Cards & Color Contrast Fix", 
     os.path.join(BEFORE_CROPS, "hod_sub_cards.png"), 
     os.path.join(AFTER_CROPS, "hod_light_sub_cards.png"), 
     os.path.join(ARTIFACT_DIR, "compare_hod_substitutions.png")),
     
    ("HOD Dark Mode Contrast (Eliminated Brown/Coffee Inversion)", 
     os.path.join(BEFORE_CROPS, "hod_dark_sub_cards.png"), 
     os.path.join(AFTER_CROPS, "hod_dark_sub_cards.png"), 
     os.path.join(ARTIFACT_DIR, "compare_hod_dark_contrast.png")),
     
    ("HOD Timetable Schedule & Day Selector", 
     os.path.join(BEFORE_CROPS, "hod_tt_header.png"), 
     os.path.join(AFTER_CROPS, "hod_light_tt_header.png"), 
     os.path.join(ARTIFACT_DIR, "compare_hod_timetable.png")),
]

for title, b_path, a_path, out_path in pairs:
    create_pair(title, b_path, a_path, out_path)
