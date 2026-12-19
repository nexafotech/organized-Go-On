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

base_h = {'Authorization': f'Bearer {token}', 'CATALYST-ORG': '60091639007'}
proj_id = '80167000000041010'
app_id = '80167000000038008'
url = f'https://api.catalyst.zoho.in/baas/v1/project/{proj_id}/appsail/{app_id}/status'

# 1. Query params
r1 = requests.put(f"{url}?status=false", headers=base_h)
print("Query ?status=false ->", r1.status_code, r1.text[:120])

# 2. Form data
r2 = requests.put(url, headers=base_h, data={'status': 'false'})
print("Form {'status': 'false'} ->", r2.status_code, r2.text[:120])

# 3. Form data boolean
r3 = requests.put(url, headers=base_h, data={'status': False})
print("Form {'status': False} ->", r3.status_code, r3.text[:120])

# 4. JSON
r4 = requests.put(url, headers={**base_h, 'Content-Type': 'application/json'}, json={'status': 'false'})
print("JSON {'status': 'false'} ->", r4.status_code, r4.text[:120])

# 5. JSON boolean
r5 = requests.put(url, headers={**base_h, 'Content-Type': 'application/json'}, json={'status': False})
print("JSON {'status': False} ->", r5.status_code, r5.text[:120])
