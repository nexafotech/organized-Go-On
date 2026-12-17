import os
import zipfile
import sqlite3
import shutil

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUNDLE_PATH = os.path.join(BASE_DIR, "backups", "deploy_bundle.zip")
TEMP_BUNDLE = os.path.join(BASE_DIR, "backups", "deploy_bundle_temp.zip")
VACUUMED_DB = os.path.join(BASE_DIR, "backups", "attendance_system_vacuumed.db")

print("Updating deploy_bundle.zip with latest attendance_system.db and app code...")

# 1. Vacuum database
if os.path.exists(VACUUMED_DB):
    try:
        os.remove(VACUUMED_DB)
    except Exception:
        pass

conn = sqlite3.connect(os.path.join(BASE_DIR, "attendance_system.db"))
conn.execute(f"VACUUM INTO '{VACUUMED_DB}'")
conn.close()
vac_size = os.path.getsize(VACUUMED_DB) / (1024 * 1024)
print(f"Vacuumed DB prepared: {vac_size:.2f} MB")

# Files to update/include at root
root_files_map = {
    "main.py": os.path.join(BASE_DIR, "main.py"),
    "app-config.json": os.path.join(BASE_DIR, "app-config.json"),
    "catalyst.json": os.path.join(BASE_DIR, "catalyst.json"),
    "requirements.txt": os.path.join(BASE_DIR, "requirements.txt"),
    "attendance_system.db": VACUUMED_DB,
}

# We will read existing bundle and replace root files and app/ files
with zipfile.ZipFile(BUNDLE_PATH, "r") as zf_in:
    with zipfile.ZipFile(TEMP_BUNDLE, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf_out:
        # Copy everything except root_files and app/ and data/
        for item in zf_in.infolist():
            fn = item.filename
            if fn in root_files_map or fn.startswith("app/") or fn.startswith("secrets/") or fn.startswith("data/apk_releases/") or fn.startswith("dist/") or fn.endswith(".apk"):
                continue
            zf_out.writestr(item, zf_in.read(fn))

        # Now write fresh root_files
        for rf_name, fp in root_files_map.items():
            if os.path.exists(fp):
                zf_out.write(fp, rf_name)
                print(f"Added fresh {rf_name}")

        # Now write fresh app/ directory
        app_dir = os.path.join(BASE_DIR, "app")
        for root, dirs, files in os.walk(app_dir):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if f.endswith(".pyc") or f.endswith(".pyo"):
                    continue
                full_p = os.path.join(root, f)
                rel_p = os.path.relpath(full_p, BASE_DIR).replace("\\", "/")
                zf_out.write(full_p, rel_p)

        # Include VAPID keys for stable Web Push subscriptions
        for sec_rel in ("secrets/vapid_private_key.pem", "secrets/vapid_public_key.txt"):
            sec_fp = os.path.join(BASE_DIR, sec_rel.replace("/", os.sep))
            if os.path.isfile(sec_fp):
                zf_out.write(sec_fp, sec_rel)
                print(f"Added {sec_rel}")

        # Include ONLY the single active APK release binary for direct AppSail OTA download
        rel_dir = os.path.join(BASE_DIR, "data", "apk_releases")
        if os.path.isdir(rel_dir) and os.environ.get("SKIP_BUNDLE_APK", "").lower() not in ("1", "true"):
            apks = [
                os.path.join(rel_dir, f)
                for f in os.listdir(rel_dir)
                if f.lower().endswith(".apk") and os.path.isfile(os.path.join(rel_dir, f))
            ]
            if apks:
                apks.sort(key=lambda p: os.path.getmtime(p), reverse=True)
                newest_apk = apks[0]
                rel_apk = os.path.relpath(newest_apk, BASE_DIR).replace("\\", "/")
                zf_out.write(newest_apk, rel_apk)
                print(f"Added active APK {rel_apk}")

os.replace(TEMP_BUNDLE, BUNDLE_PATH)
new_size = os.path.getsize(BUNDLE_PATH) / (1024 * 1024)
print(f"deploy_bundle.zip successfully updated ({new_size:.2f} MB)!")
