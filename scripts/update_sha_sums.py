import os
import hashlib

def sha256_of(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

files = ['go-on-v2.2.6.apk', 'go-On-latest.apk', 'go-on-v2.2.6-debug.apk', 'go-On-latest-debug.apk']
out = []
for fname in files:
    full_p = os.path.join('dist', fname)
    if os.path.exists(full_p):
        out.append(f"{sha256_of(full_p)}  {fname}")

with open('dist/SHA256SUMS.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out) + '\n')
print("Successfully updated dist/SHA256SUMS.txt")
