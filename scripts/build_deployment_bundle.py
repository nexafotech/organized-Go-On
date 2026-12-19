import os
import zipfile
import time

def build_bundle():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    output_zip = os.path.join(base_dir, "backups", "deploy_bundle.zip")
    os.makedirs(os.path.dirname(output_zip), exist_ok=True)
    
    start_time = time.time()
    print(f"Building deployment bundle at: {output_zip}")
    
    exclude_lib_dirs = {
        "cv2", "opencv_python_headless.libs", "grpc", "__pycache__"
    }
    raw_size = 0
    file_count = 0
    
    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        # 1. Root files
        root_files = ["main.py", "app-config.json", "catalyst.json", "requirements.txt"]
        for rf in root_files:
            fp = os.path.join(base_dir, rf)
            if os.path.exists(fp):
                sz = os.path.getsize(fp)
                raw_size += sz
                file_count += 1
                zf.write(fp, rf)
                print(f"Added root file: {rf} ({sz / (1024*1024):.2f} MB)")
                
        # Vacuumed SQLite database seed
        vac_db = os.path.join(base_dir, "backups", "attendance_system_vacuumed.db")
        if os.path.exists(vac_db):
            try:
                os.remove(vac_db)
            except Exception:
                pass
        import sqlite3
        src_db = os.path.join(base_dir, "attendance_system.db")
        conn = sqlite3.connect(src_db)
        conn.execute(f"VACUUM INTO '{vac_db}'")
        conn.close()
        sz = os.path.getsize(vac_db)
        raw_size += sz
        file_count += 1
        zf.write(vac_db, "attendance_system.db")
        print(f"Added vacuumed database as attendance_system.db ({sz / (1024*1024):.2f} MB)")
                
        # 2. app directory
        app_dir = os.path.join(base_dir, "app")
        for r, d, files in os.walk(app_dir):
            d[:] = [x for x in d if x != "__pycache__"]
            for f in files:
                if f.endswith(".pyc") or f.endswith(".pyo"):
                    continue
                fp = os.path.join(r, f)
                rel = os.path.relpath(fp, base_dir).replace("\\", "/")
                sz = os.path.getsize(fp)
                raw_size += sz
                file_count += 1
                zf.write(fp, rel)
                
        # 2.5 secrets directory (Firebase Admin SDK & persistent VAPID keys)
        secrets_dir = os.path.join(base_dir, "secrets")
        if os.path.isdir(secrets_dir):
            for fname in sorted(os.listdir(secrets_dir)):
                fp = os.path.join(secrets_dir, fname)
                if os.path.isfile(fp) and not fname.startswith("."):
                    rel = os.path.relpath(fp, base_dir).replace("\\", "/")
                    sz = os.path.getsize(fp)
                    raw_size += sz
                    file_count += 1
                    zf.write(fp, rel)
                    print(f"Added secret file: {rel} ({sz / 1024:.1f} KB)")

        # 3. lib directory (pre-bundled Linux x86_64 dependencies including .dist-info for metadata)
        lib_dir = os.path.join(base_dir, "lib")
        for r, d, files in os.walk(lib_dir):
            d[:] = [x for x in d if x not in exclude_lib_dirs and not any(ex in x for ex in ["opencv", "grpcio"])]
            rel_dir = os.path.relpath(r, lib_dir).replace("\\", "/")
            parts = rel_dir.split("/")
            if any(p in exclude_lib_dirs or any(ex in p for ex in ["opencv", "grpcio"]) for p in parts):
                continue
            for f in files:
                if f.endswith(".pyc") or f.endswith(".pyo"):
                    continue
                fp = os.path.join(r, f)
                rel = os.path.relpath(fp, base_dir).replace("\\", "/")
                sz = os.path.getsize(fp)
                raw_size += sz
                file_count += 1
                zf.write(fp, rel)
                
    zip_size = os.path.getsize(output_zip)
    duration = time.time() - start_time
    print(f"\nBundle built in {duration:.1f}s!")
    print(f"Total files:    {file_count}")
    print(f"Uncompressed:  {raw_size / (1024*1024):.2f} MB")
    print(f"Compressed:    {zip_size / (1024*1024):.2f} MB")
    return output_zip

if __name__ == "__main__":
    build_bundle()
