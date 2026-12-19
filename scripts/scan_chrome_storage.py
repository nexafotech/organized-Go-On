import os
import glob

base = r"C:\Users\rethi\AppData\Local\Google\Chrome\User Data"
for p in glob.glob(os.path.join(base, "**", "Local Storage", "leveldb", "*.ldb"), recursive=True):
    try:
        with open(p, "rb") as f:
            data = f.read()
            if b"localhost" in data or b"127.0.0.1" in data or b"am_token" in data or b"721025149001" in data:
                print("Found match in:", p)
    except Exception as e:
        pass
print("Done scan.")
