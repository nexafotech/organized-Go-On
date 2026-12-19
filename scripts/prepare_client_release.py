import os
import shutil
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_WEB = os.path.join(BASE_DIR, "mobile", "build", "web")
CLIENT_DIR = os.path.join(BASE_DIR, "client")

def prepare_release():
    print("Preparing client release from mobile/build/web...")
    if not os.path.exists(BUILD_WEB):
        raise FileNotFoundError(f"Build directory {BUILD_WEB} does not exist.")

    # 1. Update flutter_bootstrap.js to point canvasKitBaseUrl to gstatic CDN
    boot_path = os.path.join(BUILD_WEB, "flutter_bootstrap.js")
    with open(boot_path, "r", encoding="utf-8") as f:
        boot_code = f.read()

    # Clean out any canvaskit/ base url overrides
    boot_code = re.sub(r'canvasKitBaseUrl:\s*"canvaskit/",\s*', '', boot_code)
    target_config = 'canvasKitBaseUrl: "https://www.gstatic.com/flutter-canvaskit/deb287481e3ce9468f3434937ced4240a70539ca/",'
    if target_config not in boot_code:
        boot_code = re.sub(
            r'(_flutter\.loader\.load\(\s*\{[^\}]*config:\s*\{)',
            r'\1\n    ' + target_config,
            boot_code
        )
        if target_config not in boot_code:
            boot_code = re.sub(
                r'(_flutter\.loader\.load\(\s*\{)',
                r'\1\n  config: {\n    ' + target_config + '\n  },',
                boot_code
            )
    with open(boot_path, "w", encoding="utf-8") as f:
        f.write(boot_code)
    print("Cleaned and updated flutter_bootstrap.js with gstatic CDN CanvasKit URL.")

    # 2. Update index.html with base href, performance preconnect and preloads
    index_path = os.path.join(BUILD_WEB, "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        html = f.read()

    # Ensure base href points to Catalyst webapp mount point /app/
    html = re.sub(r'<base\s+href="[^"]*"\s*>', '<base href="/app/">', html)

    preload_block = """  <!-- Ultra-Fast Performance Preconnect & Preloads -->
  <link rel="preconnect" href="https://www.gstatic.com" crossorigin>
  <link rel="preload" href="https://www.gstatic.com/flutter-canvaskit/deb287481e3ce9468f3434937ced4240a70539ca/canvaskit.wasm" as="fetch" crossorigin="anonymous">
  <link rel="preload" href="https://www.gstatic.com/flutter-canvaskit/deb287481e3ce9468f3434937ced4240a70539ca/canvaskit.js" as="script">
  <link rel="preload" href="main.dart.js" as="script">"""

    if "https://www.gstatic.com" not in html:
        html = html.replace('<link rel="preload" href="main.dart.js" as="script">', preload_block)
    
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html)
    print("Injected base href=/app/, preconnect & CanvasKit preloads into index.html.")

    # 3. Synchronize to client/
    os.makedirs(CLIENT_DIR, exist_ok=True)
    # Copy essential files
    for item in os.listdir(BUILD_WEB):
        s = os.path.join(BUILD_WEB, item)
        d = os.path.join(CLIENT_DIR, item)
        if os.path.isdir(s):
            if item == "canvaskit":
                # Copy canvaskit structure if missing
                if not os.path.exists(d):
                    shutil.copytree(s, d)
            else:
                if os.path.exists(d):
                    shutil.rmtree(d)
                shutil.copytree(s, d)
        else:
            shutil.copy2(s, d)

    # 4. Copy index.html to 404.html for SPA fallback
    four_oh_four = os.path.join(CLIENT_DIR, "404.html")
    shutil.copy2(os.path.join(CLIENT_DIR, "index.html"), four_oh_four)

    print("Successfully synchronized web build to client/!")

if __name__ == "__main__":
    prepare_release()
