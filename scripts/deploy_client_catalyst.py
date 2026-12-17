import os
import sys
import time
import json
import socket
import zipfile
import subprocess
import requests
import urllib3.util.connection as urllib3_cn

# Force IPv4 to avoid IPv6 TLS handshake resets on Windows hosts
urllib3_cn.allowed_gai_family = lambda: socket.AF_INET

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ID = "80167000000140010"
ORG_ID = "60091639007"
CLIENT_DIR = os.path.join(BASE_DIR, "client")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
CLIENT_ZIP_PATH = os.path.join(BACKUP_DIR, "client_bundle.zip")

def get_catalyst_token():
    print("[1/4] Acquiring fresh Catalyst access token via CLI...")
    js_code = "const a=require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default; const c=require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential').default; a(); c.getAccessToken().then(console.log);"
    res = subprocess.run(["node", "-e", js_code], capture_output=True, text=True, check=True)
    token = res.stdout.strip().splitlines()[-1]
    if not token or len(token) < 20:
        raise ValueError(f"Failed to acquire token: {res.stdout} {res.stderr}")
    print(f"Token acquired successfully (length: {len(token)}).")
    return token

def create_client_zip():
    print("[2/4] Zipping client directory (excluding redundant local canvaskit binaries)...")
    os.makedirs(BACKUP_DIR, exist_ok=True)
    if os.path.exists(CLIENT_ZIP_PATH):
        os.remove(CLIENT_ZIP_PATH)
        
    file_count = 0
    with zipfile.ZipFile(CLIENT_ZIP_PATH, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, dirs, files in os.walk(CLIENT_DIR):
            # Exclude redundant local canvaskit and split ONNX models to keep bundle well under Catalyst Hosting limits
            dirs[:] = [d for d in dirs if d not in ("canvaskit", "models")]
            for file in files:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, CLIENT_DIR).replace('\\', '/')
                zf.write(file_path, rel_path)
                file_count += 1
                
    sz = os.path.getsize(CLIENT_ZIP_PATH)
    print(f"Packaged {file_count} files into {CLIENT_ZIP_PATH} ({sz / (1024*1024):.2f} MB)")
    return sz

def deploy_client():
    zip_size = create_client_zip()
    token = get_catalyst_token()
    
    url = f"https://api.catalyst.zoho.in/baas/v1/project/{PROJECT_ID}/webapp"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.catalyst.v2+json",
        "X-CATALYST-Environment": "Development",
        "CATALYST-ORG": ORG_ID
    }
    
    print(f"[3/4] Streaming client bundle to Catalyst Web Hosting...")
    print(f"Target: {url}")
    print(f"Size: {zip_size / (1024*1024):.2f} MB")
    
    start_time = time.time()
    session = requests.Session()
    
    with open(CLIENT_ZIP_PATH, "rb") as f:
        files = {
            "app_zip": ("client_bundle.zip", f, "application/zip")
        }
        
        response = session.post(
            url,
            headers=headers,
            files=files,
            timeout=1800
        )
        
    duration = time.time() - start_time
    print(f"\n[4/4] Upload finished in {duration:.1f}s with HTTP {response.status_code}")
    print("Response text:")
    print(response.text)
    
    if response.status_code in (200, 201):
        try:
            data = response.json()
            print("\n>>> DEPLOYMENT SUCCESSFUL! <<<")
            print(json.dumps(data, indent=2))
            return True
        except Exception:
            print("\n>>> DEPLOYMENT SUCCEEDED (Non-JSON response) <<<")
            return True
    else:
        print(f"\n>>> DEPLOYMENT FAILED with status {response.status_code} <<<")
        return False

if __name__ == "__main__":
    success = deploy_client()
    sys.exit(0 if success else 1)
