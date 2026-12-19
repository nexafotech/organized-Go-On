import os
import sys
import time
import json
import socket
import subprocess
import requests
import urllib3.util.connection as urllib3_cn

# Force IPv4 to avoid IPv6 TLS handshake resets on Windows hosts
urllib3_cn.allowed_gai_family = lambda: socket.AF_INET

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ID = "80167000000140010"
ORG_ID = "60091639007"
BUNDLE_PATH = os.path.join(BASE_DIR, "backups", "deploy_bundle.zip")
APPSAIL_URL = "https://go-on-backend-50047625121.development.catalystappsail.in"

def get_catalyst_token():
    print("[1/5] Refreshing fresh Catalyst OAuth access token via Zoho Accounts...")
    cmd = [
        "node", "-e",
        """
        const authNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
        const cred = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential').default;
        authNeeds();
        const c = cred.globalSelf;
        console.log(JSON.stringify({rToken: c.rToken, clientId: c.client.id, clientSecret: c.client.secret}));
        """
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    info = json.loads(res.stdout.strip().splitlines()[-1])
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    tok_sess = requests.Session()
    tok_sess.mount("https://", HTTPAdapter(max_retries=Retry(total=5, backoff_factor=2, allowed_methods=["POST", "PUT", "GET"])))
    tok_resp = tok_sess.post(
        "https://accounts.zoho.in/oauth/v2/token",
        data={
            "refresh_token": info["rToken"],
            "client_id": info["clientId"],
            "client_secret": info["clientSecret"],
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    tok_resp.raise_for_status()
    token = tok_resp.json().get("access_token", "")
    if not token or len(token) < 20:
        raise ValueError("Failed to refresh Catalyst OAuth token")
    print(f"Fresh token acquired successfully (length: {len(token)}).")
    return token

def deploy_appsail():
    if not os.path.exists(BUNDLE_PATH):
        raise FileNotFoundError(f"Bundle not found at {BUNDLE_PATH}")
        
    bundle_size = os.path.getsize(BUNDLE_PATH)
    print(f"[2/5] Deployment bundle ready: {BUNDLE_PATH} ({bundle_size / (1024*1024):.2f} MB)")

    token = get_catalyst_token()
    
    url = f"https://api.catalyst.zoho.in/baas/v1/project/{PROJECT_ID}/appsail/upsert"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.catalyst.v2+json",
        "X-CATALYST-Environment": "Development",
        "CATALYST-ORG": ORG_ID
    }

    staging_secret = (os.getenv("GOON_STAGING_SECRET_KEY") or os.getenv("SECRET_KEY") or "").strip()
    if not staging_secret or len(staging_secret) < 32:
        raise RuntimeError(
            "Missing or weak GOON_STAGING_SECRET_KEY (or SECRET_KEY) environment variable (>= 32 chars). "
            "Do not hardcode secret keys in deploy scripts."
        )

    env_vars = {
        "ENVIRONMENT": "development",
        "COOKIE_SECURE": "true",
        "PYTHONUNBUFFERED": "1",
        "DATABASE_URL": "sqlite:////tmp/attendance_system.db",
        "SECRET_KEY": staging_secret,
        "PORT": "9000",
        "FACE_MODEL_BASE_URL": "https://huggingface.co/Aitrepreneur/insightface/resolve/main/models/buffalo_l",
    }
    secrets_dir = os.path.join(BASE_DIR, "secrets")
    if os.path.isdir(secrets_dir):
        for fname in sorted(os.listdir(secrets_dir)):
            if fname.endswith(".json") and ("firebase" in fname.lower() or "service" in fname.lower()):
                with open(os.path.join(secrets_dir, fname), "r", encoding="utf-8") as f_sec:
                    env_vars["FIREBASE_CREDENTIALS_JSON"] = f_sec.read().strip()
                print(f"Loaded Firebase service account credentials from secrets/{fname} (redacted).")
                break

    configuration = {
        "startup_command": "python3 main.py",
        "port": 9000,
        "environment": {
            "variables": env_vars
        }
    }

    data = {
        "name": "go-on-backend",
        "stack": "python_3_11",
        "memory": "1024",
        "configuration": json.dumps(configuration)
    }

    print(f"[3/5] Uploading bundle directly to Zoho Catalyst via OpenSSL HTTPS stream...")
    print(f"Target: {url}")
    print(f"Payload configuration keys: {list(env_vars.keys())}")
    
    start_time = time.time()
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=Retry(total=3, backoff_factor=2, allowed_methods=["PUT", "GET"])))
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.catalyst.v2+json",
        "X-CATALYST-Environment": "Development",
        "CATALYST-ORG": ORG_ID,
    }
    with open(BUNDLE_PATH, "rb") as bundle_f:
        files = {
            "code": ("deploy_bundle.zip", bundle_f, "application/zip"),
        }
        response = session.put(
            url,
            headers=headers,
            data=data,
            files=files,
            timeout=1800,
        )

    duration = time.time() - start_time
    http_code = response.status_code
    body_text = response.text or ""
    print(f"\n[4/5] Upload request completed in {duration:.1f}s!")
    print(f"HTTP Status: {http_code}")
    try:
        res_json = response.json()
        print("Status:", res_json.get("status"), "| URL:", (res_json.get("data") or {}).get("url"))
    except Exception:
        res_json = {}
        print(f"Response preview: {body_text[:400]}")

    if http_code not in (200, 201) or res_json.get("status") != "success":
        print("[ERROR] AppSail deployment failed!")
        sys.exit(1)
    app_data = res_json.get("data", {})
    service_id = app_data.get("id")
    assigned_url = app_data.get("url")
    print(f"AppSail Service ID: {service_id}")
    print(f"Assigned AppSail URL: {assigned_url}")

    target_url = assigned_url or APPSAIL_URL
    print(f"\n[5/5] Deployment registered successfully! Waiting for AppSail container startup at {target_url}...")
    time.sleep(15)
    
    # Poll health check
    healthy = False
    for attempt in range(1, 30):
        try:
            h = requests.get(f"{target_url}/health", timeout=10)
            if h.status_code == 200:
                print(f"AppSail is ONLINE! Health check passed on attempt {attempt}: {h.json()}")
                healthy = True
                break
            else:
                print(f"Attempt {attempt}: HTTP {h.status_code} - {h.text[:100]}")
        except Exception as e:
            print(f"Attempt {attempt}: {type(e).__name__} - {e}")
        print(f"Waiting for container to become healthy (attempt {attempt}/30)...")
        time.sleep(10)

    if healthy:
        print("\n=== AppSail Deployment Successfully Verified! ===")
        print(f"Final Deployed URL: {target_url}")
        print(f"AppSail ID: {service_id}")
    else:
        print("\n[WARNING] AppSail health check did not pass within timeout. Inspect container logs.")

if __name__ == "__main__":
    deploy_appsail()
