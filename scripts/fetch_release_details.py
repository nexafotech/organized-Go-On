import urllib.request
import json

url = 'https://api.github.com/repos/nexafotech/organized-Go-On/releases/tags/v2.2.2-ios'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
with urllib.request.urlopen(req) as resp:
    data = json.loads(resp.read().decode('utf-8'))
    print("Release Title:", data.get('name'))
    print("Tag:", data.get('tag_name'))
    print("URL:", data.get('html_url'))
    print("Body:\n", data.get('body'))
    print("Assets:")
    for a in data.get('assets', []):
        print(f" - {a['name']} ({a['size']} bytes): {a['browser_download_url']}")
