import urllib.request
import json

def main():
    url = 'https://api.github.com/repos/nexafotech/organized-Go-On/actions/runs?per_page=5'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode('utf-8'))
        for r in data.get('workflow_runs', []):
            print(f"ID: {r['id']} | Event: {r['event']} | Status: {r['status']} | Conclusion: {r['conclusion']} | Commit: {r['head_commit']['id'][:7]} | Ref: {r.get('head_branch')} | URL: {r['html_url']}")

if __name__ == '__main__':
    main()
