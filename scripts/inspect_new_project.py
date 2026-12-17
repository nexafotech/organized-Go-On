import subprocess
import requests
import json

node_code = """
const AuthNeeds = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/command_needs/auth').default;
const cred = require('C:/Users/rethi/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential').default;
AuthNeeds();
const c = cred.globalSelf;
console.log(JSON.stringify({rToken: c.rToken, clientId: c.client.id, clientSecret: c.client.secret}));
"""
info = json.loads(subprocess.run(['node', '-e', node_code], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])
token = requests.post('https://accounts.zoho.in/oauth/v2/token', data={'refresh_token': info['rToken'], 'client_id': info['clientId'], 'client_secret': info['clientSecret'], 'grant_type': 'refresh_token'}).json()['access_token']

headers = {'Authorization': f'Bearer {token}', 'CATALYST-ORG': '60091639007'}
proj_id = '80167000000140010'

# 1. Project details
r = requests.get(f'https://api.catalyst.zoho.in/baas/v1/project/{proj_id}', headers=headers).json()
print("=== PROJECT DETAILS ===")
print("Project Name:", r['data']['project_name'])
print("Project ID:", r['data']['id'])
print("Project Type:", r['data'].get('project_type'))
print("Created Time:", r['data'].get('created_time'))
print("Created By:", r['data'].get('created_by', {}).get('email_id'))

print("\n=== ENVIRONMENTS ===")
for env in r['data'].get('env_details', []):
    print("  - Name:", env.get('env_name'), "| ID:", env.get('id'), "| Type:", env.get('env_type'), "| Default:", env.get('is_default'), "| ZGID:", env.get('env_zgid'))

# 2. Check AppSail services in this project
for env in ['Development', 'Production']:
    h = dict(headers)
    h['X-CATALYST-Environment'] = env
    ra = requests.get(f'https://api.catalyst.zoho.in/baas/v1/project/{proj_id}/appsail', headers=h).json()
    print(f"\n=== APPSAIL ({env}) ===")
    print("Status:", ra.get('status'))
    data = ra.get('data')
    if isinstance(data, list):
        print("Count:", len(data))
        for a in data:
            print("  AppSail Name:", a.get('name'), "| ID:", a.get('id'), "| URL:", a.get('url'))
    else:
        print("Data:", data)

# 3. Check Web Client
for env in ['Development', 'Production']:
    h = dict(headers)
    h['X-CATALYST-Environment'] = env
    rw = requests.get(f'https://api.catalyst.zoho.in/baas/v1/project/{proj_id}/webapp', headers=h).json()
    print(f"\n=== WEB CLIENT ({env}) ===")
    print("Status:", rw.get('status'))
    wd = rw.get('data') or {}
    if wd:
        print("  App Name:", wd.get('app_name'), "| URL Prefix:", wd.get('url_prefix'))
