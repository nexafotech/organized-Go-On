import os
import shutil
import json

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
web_build = os.path.join(base_dir, "mobile", "build", "web")
client_dir = os.path.join(base_dir, "client")

print("Copying fresh build artifacts from mobile/build/web to client/...")

for item in os.listdir(web_build):
    src = os.path.join(web_build, item)
    dst = os.path.join(client_dir, item)
    if os.path.isdir(src):
        if item == "canvaskit":
            continue
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        if item == "index.html":
            with open(src, "r", encoding="utf-8") as f:
                content = f.read()
            if '<base href="/">' in content:
                content = content.replace('<base href="/">', '<base href="/app/">')
            elif '<base href="/app/">' not in content:
                content = content.replace("<head>", '<head>\n  <base href="/app/">')
            with open(dst, "w", encoding="utf-8") as f:
                f.write(content)
            with open(os.path.join(client_dir, "404.html"), "w", encoding="utf-8") as f:
                f.write(content)
            print("Updated index.html and 404.html with base href /app/")
        elif item.startswith("flutter_bootstrap.js"):
            with open(src, "r", encoding="utf-8") as f:
                content = f.read()
            # Point canvaskit to Google gstatic CDN matching exact engine revision
            content = content.replace(
                'canvasKitBaseUrl: "canvaskit/"',
                'canvasKitBaseUrl: "https://www.gstatic.com/flutter-canvaskit/deb287481e3ce9468f3434937ced4240a70539ca/"'
            )
            content = content.replace('"useLocalCanvasKit":true', '"useLocalCanvasKit":false')
            with open(dst, "w", encoding="utf-8") as f:
                f.write(content)
            print("Configured flutter_bootstrap.js to load CanvasKit from Google gstatic CDN.")
        else:
            shutil.copy2(src, dst)

client_pkg = {
    "name": "go-on-web",
    "version": "2.2.20",
    "homepage": "index.html",
    "404": "404.html"
}
with open(os.path.join(client_dir, "client-package.json"), "w", encoding="utf-8") as f:
    json.dump(client_pkg, f, indent=2)

ver_json = {
    "app_name": "attendance_marker_mobile",
    "version": "2.2.20",
    "build_number": "40",
    "package_name": "attendance_marker_mobile"
}
with open(os.path.join(client_dir, "version.json"), "w", encoding="utf-8") as f:
    json.dump(ver_json, f, indent=2)

print("Client files prepared successfully!")
