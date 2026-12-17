import urllib.request

url = 'https://github.com/nexafotech/organized-Go-On/releases/download/v2.2.2-ios/SHA256SUMS.txt'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
try:
    with urllib.request.urlopen(req) as resp:
        content = resp.read().decode('utf-8')
        print("=== SHA256SUMS.txt ===")
        print(content)
        with open('dist/SHA256SUMS.txt', 'w') as f:
            f.write(content)
except Exception as e:
    print("Error:", e)
