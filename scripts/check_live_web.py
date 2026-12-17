import urllib.request
import json
import re

url_v = 'https://go-on.nexafotech.com/app/version.json'
try:
    with urllib.request.urlopen(url_v, timeout=10) as r:
        print('Live version.json:', r.read().decode())
except Exception as e:
    print('version.json error:', e)

url_app = 'https://go-on.nexafotech.com/app/'
try:
    req = urllib.request.Request(url_app, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=10) as r:
        html = r.read().decode()
        print('Live HTML length:', len(html))
        scripts = re.findall(r'src=["\']([^"\']+)["\']', html)
        print('Scripts:', scripts)
except Exception as e:
    print('HTML error:', e)
