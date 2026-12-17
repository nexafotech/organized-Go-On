import shutil
import os

# 1. Copy web to client
for item in os.listdir('mobile/build/web'):
    s = os.path.join('mobile/build/web', item)
    d = os.path.join('client', item)
    if os.path.isdir(s):
        if os.path.exists(d):
            shutil.rmtree(d)
        shutil.copytree(s, d)
    else:
        shutil.copy2(s, d)

# 2. Patch flutter_bootstrap.js to use gstatic CDN
fb_path = 'client/flutter_bootstrap.js'
with open(fb_path, 'r', encoding='utf-8') as f:
    fb = f.read()

target_str = 'canvasKitBaseUrl: "canvaskit/"'
replace_str = 'canvasKitBaseUrl: "https://www.gstatic.com/flutter-canvaskit/deb287481e3ce9468f3434937ced4240a70539ca/"'
if target_str in fb:
    fb = fb.replace(target_str, replace_str)
    with open(fb_path, 'w', encoding='utf-8') as f:
        f.write(fb)
    print("Patched flutter_bootstrap.js to gstatic CDN")
else:
    print("flutter_bootstrap.js already patched or using gstatic")

# 3. Ensure client-package.json
with open('client/client-package.json', 'w', encoding='utf-8') as f:
    f.write('{\n  "name": "go-on-web",\n  "version": "2.2.6",\n  "homepage": "index.html"\n}\n')

print("Client directory prepped and ready for deployment.")
