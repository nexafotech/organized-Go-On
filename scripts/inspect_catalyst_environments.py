import subprocess
import requests
import json

# 1. Refresh OAuth Token
node_code = """
const AuthNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const cred = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential').default;
AuthNeeds();
const c = cred.globalSelf;
console.log(JSON.stringify({rToken: c.rToken, clientId: c.client.id, clientSecret: c.client.secret}));
"""
info = json.loads(subprocess.run(['node', '-e', node_code], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])

token_resp = requests.post(
    'https://accounts.zoho.in/oauth/v2/token',
    data={
        'refresh_token': info['rToken'],
        'client_id': info['clientId'],
        'client_secret': info['clientSecret'],
        'grant_type': 'refresh_token'
    },
    timeout=10
)
token = token_resp.json()['access_token']
print(f"Token refreshed successfully: {token[:15]}...")

project_id = '80167000000041010'
headers = {
    'Authorization': f'Bearer {token}',
    'CATALYST-ORG': '60091639007'
}

# 2. Get Project Environments
proj_res = subprocess.run([
    'curl.exe', '-sS', f'https://api.catalyst.zoho.in/baas/v1/project/{project_id}',
    '-H', f'Authorization: Bearer {token}',
    '-H', 'CATALYST-ORG: 60091639007'
], capture_output=True, text=True)
proj_data = json.loads(proj_res.stdout)
print("\n=== PROJECT DETAILS ===")
print("Project Name:", proj_data['data']['project_name'])
print("Project ID:", proj_data['data']['id'])
print("Environments:")
for e in proj_data['data']['env_details']:
    print(f"  - {e['env_name']} (ID: {e['id']}, Type: {e['env_type']}, Default: {e['is_default']}, ZGID: {e.get('env_zgid')})")

# 3. Get AppSail for Development and Production
for env in ['Development', 'Production']:
    app_res = subprocess.run([
        'curl.exe', '-sS', f'https://api.catalyst.zoho.in/baas/v1/project/{project_id}/appsail',
        '-H', f'Authorization: Bearer {token}',
        '-H', 'CATALYST-ORG: 60091639007',
        '-H', f'X-CATALYST-Environment: {env}'
    ], capture_output=True, text=True)
    app_data = json.loads(app_res.stdout)
    print(f"\n=== APPSAIL ({env}) ===")
    for a in app_data.get('data', []):
        dep = a.get('deployment', {})
        print(f"  Name: {a.get('name')}")
        print(f"  URL: {a.get('url')}")
        print(f"  Status: {a.get('status')}")
        print(f"  Stack: {a.get('stack')}")
        print(f"  Startup Command: {a.get('configuration', {}).get('startup_command')}")
        print(f"  Port: {a.get('configuration', {}).get('port')}")
        print(f"  Memory: {a.get('configuration', {}).get('memory')} MB")
        print(f"  Last Deployment Time: {dep.get('readable_deployment_time')} (Source: {dep.get('source')}, ID: {dep.get('deployment_id')})")

# 4. Get Web Client for Development and Production
for env in ['Development', 'Production']:
    web_res = subprocess.run([
        'curl.exe', '-sS', f'https://api.catalyst.zoho.in/baas/v1/project/{project_id}/webapp',
        '-H', f'Authorization: Bearer {token}',
        '-H', 'CATALYST-ORG: 60091639007',
        '-H', f'X-CATALYST-Environment: {env}'
    ], capture_output=True, text=True)
    try:
        web_data = json.loads(web_res.stdout)
        wd = web_data.get('data', {})
        print(f"\n=== WEB CLIENT ({env}) ===")
        print(f"  App Name: {wd.get('app_name')}")
        print(f"  URL Prefix: {wd.get('url_prefix')}")
        print(f"  Modified Time: {wd.get('modified_time')}")
    except Exception as e:
        print(f"Web Client ({env}) error: {e}")
