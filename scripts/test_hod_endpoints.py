import sys
sys.path.insert(0, '.')
import requests
import re
from app.core.security import create_access_token

# Test tokens
token_cse = create_access_token(subject=1411, role='HOD')
token_mathu = create_access_token(subject=1458, role='HOD')

headers_cse = {'Authorization': f'Bearer {token_cse}'}
headers_mathu = {'Authorization': f'Bearer {token_mathu}'}

with open('app/api/hod.py', 'r', encoding='utf-8') as f:
    text = f.read()

get_routes = re.findall(r'@router\.get\([\'"]([^\'"]+)[\'"]', text)

print(f"Found {len(get_routes)} GET routes in hod.py")

for r in get_routes:
    if '{' in r:
        continue # skip parameterized for bulk scan
    
    url = f"http://127.0.0.1:8000/api/v1/hod{r}"
    resp_cse = requests.get(url, headers=headers_cse)
    resp_mathu = requests.get(url, headers=headers_mathu)
    
    status_cse = resp_cse.status_code
    status_mathu = resp_mathu.status_code
    
    print(f"{r:35} | cse: {status_cse:3} (len {len(resp_cse.text)}) | mathu: {status_mathu:3} (len {len(resp_mathu.text)})")
    if status_cse != 200:
        print(f"   [CSE ERROR] {resp_cse.text[:100]}")
    if status_mathu != 200:
        print(f"   [MATHU ERROR] {resp_mathu.text[:100]}")
