import os
from PIL import Image
import xml.etree.ElementTree as ET

BEFORE_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_screens"
AFTER_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_screens_after"
CROPS_BEFORE = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\crops"
CROPS_AFTER = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\crops_after"

print("=== VERIFYING BEFORE VS AFTER VISUAL & DESIGN TOKENS ===")

def analyze_brown_clash(img_path):
    if not os.path.exists(img_path):
        return None
    img = Image.open(img_path).convert("RGB")
    # Count pixels near #2B1A13 (43, 26, 19) or #F1EAE1 (241, 234, 225) or #5D4037 (93, 64, 55)
    w, h = img.size
    total = w * h
    brown_count = 0
    coffee_light_count = 0
    for r, g, b in img.getdata():
        if abs(r - 43) < 15 and abs(g - 26) < 15 and abs(b - 19) < 15:
            brown_count += 1
        elif abs(r - 241) < 15 and abs(g - 234) < 15 and abs(b - 225) < 15:
            coffee_light_count += 1
    return {
        "total": total,
        "brown_dark_pct": round(brown_count / total * 100, 2),
        "coffee_light_pct": round(coffee_light_count / total * 100, 2)
    }

print("\n--- HOD DARK SUBSTITUTION CARDS ---")
before_sub = analyze_brown_clash(os.path.join(CROPS_BEFORE, "hod_dark_sub_cards.png"))
after_sub = analyze_brown_clash(os.path.join(CROPS_AFTER, "hod_dark_sub_cards.png"))
print(f"Before: {before_sub}")
print(f"After:  {after_sub}")

print("\n--- HOD DARK OVERVIEW HEADER ---")
before_hdr = analyze_brown_clash(os.path.join(CROPS_BEFORE, "hod_dark_ov_header.png"))
after_hdr = analyze_brown_clash(os.path.join(CROPS_AFTER, "hod_dark_ov_header.png"))
print(f"Before: {before_hdr}")
print(f"After:  {after_hdr}")

print("\n--- HOD DARK TIMETABLE HEADER ---")
before_tt = analyze_brown_clash(os.path.join(CROPS_BEFORE, "hod_dark_tt_header.png"))
after_tt = analyze_brown_clash(os.path.join(CROPS_AFTER, "hod_dark_tt_header.png"))
print(f"Before: {before_tt}")
print(f"After:  {after_tt}")

# Inspect UI dump bounds
print("\n--- UI DUMP HIERARCHY COMPARISON ---")
def check_xml(xml_path):
    if not os.path.exists(xml_path):
        return "Not found"
    tree = ET.parse(xml_path)
    root = tree.getroot()
    zero_bounds = 0
    all_nodes = 0
    texts = []
    for node in root.iter('node'):
        all_nodes += 1
        b = node.attrib.get('bounds', '')
        if b == '[0,0][0,0]':
            zero_bounds += 1
        t = node.attrib.get('text', '')
        if t:
            texts.append(t)
    return {
        "nodes": all_nodes,
        "zero_bounds": zero_bounds,
        "sample_texts": texts[:8]
    }

before_0 = r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_xml\hod_tab0_overview.xml'
after_0 = r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_xml_after\hod_light_tab0_overview.xml'
before_3 = r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_xml\hod_tab3_substitute.xml'
after_3 = r'C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\audit_xml_after\hod_light_tab3_substitute.xml'

print("HOD Tab 0 UI Dump:")
print(f"Before: {check_xml(before_0)}")
print(f"After:  {check_xml(after_0)}")

print("\nHOD Tab 3 Substitute UI Dump:")
print(f"Before: {check_xml(before_3)}")
print(f"After:  {check_xml(after_3)}")
