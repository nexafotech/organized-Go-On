import os
import sys
import time
import json
import subprocess
import requests

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ID = "80167000000041010"
ORG_ID = "60091639007"
BUNDLE_PATH = os.path.join(BASE_DIR, "backups", "deploy_bundle.zip")
APPSAIL_URL = "https://goonapi.catalystappsail.in"

def get_catalyst_token():
    print("[1/4] Acquiring fresh Catalyst access token via CLI...")
    cmd = [
        "node", "-e",
        """
        const authNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
        const cred = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential').default;
        authNeeds();
        cred.getAccessToken().then(console.log).catch(err => { console.error(err); process.exit(1); });
        """
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    token = res.stdout.strip().splitlines()[-1]
    if not token or len(token) < 20:
        raise ValueError(f"Failed to acquire token: {res.stdout} {res.stderr}")
    print(f"Token acquired successfully (length: {len(token)}).")
    return token

def deploy_to_production():
    token = get_catalyst_token()
    url = f"https://api.catalyst.zoho.in/baas/v1/project/{PROJECT_ID}/appsail/upsert"

    configuration = {
        "startup_command": "python3 main.py",
        "port": 9000,
        "environment": {
            "variables": {
                "ENVIRONMENT": "production",
                "PORT": "9000"
            }
        }
    }
    config_str = json.dumps(configuration)

    curl_cmd = [
        "curl.exe", "-X", "PUT", url,
        "-H", f"Authorization: Bearer {token}",
        "-H", "Accept: application/vnd.catalyst.v2+json",
        "-H", "X-CATALYST-Environment: Production",
        "-H", f"CATALYST-ORG: {ORG_ID}",
        "-F", "name=go-on-backend",
        "-F", "stack=python_3_11",
        "-F", "memory=512",
        "-F", f"configuration={config_str}",
        "-F", f"code=@{BUNDLE_PATH};type=application/zip",
        "--keepalive-time", "5",
        "--connect-timeout", "60",
        "--max-time", "1200",
        "--no-buffer",
        "-sS"
    ]

    print("[2/4] Uploading updated bundle to Catalyst Production AppSail...")
    res = subprocess.run(curl_cmd, capture_output=True, text=True)
    print("Response:", res.stdout)
    if res.stderr:
        print("Stderr:", res.stderr)

    if res.returncode != 0 or '"status":"failure"' in res.stdout:
        print("[ERROR] Production deployment failed!")
        return False

    print("\n[3/4] Production deployment registered. Polling container health...")
    for attempt in range(1, 30):
        time.sleep(5)
        try:
            h = requests.get(f"{APPSAIL_URL}/health", timeout=10)
            if h.status_code == 200:
                print(f"AppSail Production is ONLINE! Health check passed on attempt {attempt}: {h.json()}")
                return True
        except Exception as e:
            print(f"Attempt {attempt}: waiting... ({e})")

    return False

if __name__ == "__main__":
    deploy_to_production()
