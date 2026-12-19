import subprocess
import requests
import json

# 1. Refresh OAuth token
node_code = """
const AuthNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const cred = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential').default;
AuthNeeds();
const c = cred.globalSelf;
console.log(JSON.stringify({rToken: c.rToken, clientId: c.client.id, clientSecret: c.client.secret}));
"""
info = json.loads(subprocess.run(['node', '-e', node_code], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])
token = requests.post('https://accounts.zoho.in/oauth/v2/token', data={'refresh_token': info['rToken'], 'client_id': info['clientId'], 'client_secret': info['clientSecret'], 'grant_type': 'refresh_token'}).json()['access_token']

proj_id = '80167000000041010'
app_id = '80167000000038008'

print("=== DEACTIVATING APPSAIL DEPLOYMENTS IN BOTH ENVIRONMENTS ===")
for env in ['Production', 'Development']:
    url = f'https://api.catalyst.zoho.in/baas/v1/project/{proj_id}/appsail/{app_id}/status?status=false'
    headers = {
        'Authorization': f'Bearer {token}',
        'CATALYST-ORG': '60091639007',
        'X-CATALYST-Environment': env
    }
    r = requests.put(url, headers=headers)
    print(f"[{env}] Deactivate AppSail -> HTTP {r.status_code}: {r.json().get('status')}")

print("\n=== VERIFYING FINAL STATUS IN BOTH ENVIRONMENTS ===")
for env in ['Production', 'Development']:
    url = f'https://api.catalyst.zoho.in/baas/v1/project/{proj_id}/appsail'
    headers = {
        'Authorization': f'Bearer {token}',
        'CATALYST-ORG': '60091639007',
        'X-CATALYST-Environment': env
    }
    r = requests.get(url, headers=headers).json()
    for app in r.get('data', []):
        print(f"Environment: {env:12} | AppSail: {app.get('name')} | Status: {app.get('status')} | URL: {app.get('url')}")
