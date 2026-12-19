import os
import shutil

ROOT = r"e:\originalam"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8"
EVIDENCE_DIR = os.path.join(ROOT, "GO_ON_MASTER_QA_EVIDENCE")

os.makedirs(EVIDENCE_DIR, exist_ok=True)
os.makedirs(os.path.join(EVIDENCE_DIR, "screenshots_before"), exist_ok=True)
os.makedirs(os.path.join(EVIDENCE_DIR, "screenshots_after"), exist_ok=True)
os.makedirs(os.path.join(EVIDENCE_DIR, "comparison_collages"), exist_ok=True)
os.makedirs(os.path.join(EVIDENCE_DIR, "ui_dumps"), exist_ok=True)
os.makedirs(os.path.join(EVIDENCE_DIR, "release_verification"), exist_ok=True)

# 1. Copy Before Screenshots
before_dir = os.path.join(ARTIFACT_DIR, "audit_screens")
if os.path.exists(before_dir):
    for f in os.listdir(before_dir):
        if f.endswith(".png"):
            shutil.copy2(os.path.join(before_dir, f), os.path.join(EVIDENCE_DIR, "screenshots_before", f))

# 2. Copy After Screenshots
after_dir = os.path.join(ARTIFACT_DIR, "audit_screens_after")
if os.path.exists(after_dir):
    for f in os.listdir(after_dir):
        if f.endswith(".png"):
            shutil.copy2(os.path.join(after_dir, f), os.path.join(EVIDENCE_DIR, "screenshots_after", f))

# 3. Copy Comparison Collages & Release Screens from Artifact root
for f in os.listdir(ARTIFACT_DIR):
    if f.startswith("compare_") and f.endswith(".png"):
        shutil.copy2(os.path.join(ARTIFACT_DIR, f), os.path.join(EVIDENCE_DIR, "comparison_collages", f))
    elif f.startswith("release_") and f.endswith(".png"):
        shutil.copy2(os.path.join(ARTIFACT_DIR, f), os.path.join(EVIDENCE_DIR, "release_verification", f))

# 4. Copy UI XML Dumps
xml_dir = os.path.join(ARTIFACT_DIR, "audit_xml_after")
if os.path.exists(xml_dir):
    for f in os.listdir(xml_dir):
        if f.endswith(".xml"):
            shutil.copy2(os.path.join(xml_dir, f), os.path.join(EVIDENCE_DIR, "ui_dumps", f))

total_evidence = sum(len(files) for _, _, files in os.walk(EVIDENCE_DIR))
print(f"Populated GO_ON_MASTER_QA_EVIDENCE successfully! Total files stored: {total_evidence}")
