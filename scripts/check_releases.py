import urllib.request
import json

def check_releases(repo):
    url = f'https://api.github.com/repos/{repo}/releases'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            print(f"Releases for {repo}: {len(data)}")
            for r in data[:3]:
                print(f"  Release: {r['tag_name']} | Title: {r['name']} | URL: {r['html_url']}")
                for a in r.get('assets', []):
                    print(f"    Asset: {a['name']} ({a['size'] / (1024*1024):.2f} MB) -> {a['browser_download_url']}")
    except Exception as e:
        print(f"Error for {repo}:", e)

if __name__ == '__main__':
    check_releases('nexafotech/organized-Go-On')
    check_releases('nexafotech/go-on-app')
