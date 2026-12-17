import urllib.request
import urllib.error
import json
import ssl
import hashlib
import time

ctx = ssl.create_default_context()
BASE = "https://go-on-backend-50047183810.development.catalystappsail.in"

def run_tests():
    print("=" * 60)
    print("GO-ON APK DISTRIBUTION SYSTEM VERIFICATION")
    print("Target: " + BASE)
    print("=" * 60)

    # 1. Health check
    print("\n[TEST 1] System Health Check")
    req = urllib.request.Request(f"{BASE}/health", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, context=ctx) as res:
        print(f"Status: {res.status}")
        print("Body: " + res.read().decode("utf-8"))

    # 2. Update check
    print("\n[TEST 2] Client Update Check (v2.2.5 / code 25)")
    req = urllib.request.Request(f"{BASE}/api/v1/app-updates/latest?current_version_code=25", headers={"User-Agent": "Go-On-Mobile"})
    with urllib.request.urlopen(req, context=ctx) as res:
        data = json.loads(res.read().decode("utf-8"))
        print("Response:\n" + json.dumps(data, indent=2))
        assert data.get("update_available") is True
        assert data.get("version_code") == 26
        assert data.get("version_name") == "2.2.6"
        assert "/api/v1/app-updates/download/26" in data.get("download_url")

    # 3. Download endpoint redirect check (No redirect loop, permanent URL)
    print("\n[TEST 3] Download Redirect Inspection (/api/v1/app-updates/download/26)")
    class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(NoRedirectHandler)
    req = urllib.request.Request(f"{BASE}/api/v1/app-updates/download/26", headers={"User-Agent": "Mozilla/5.0"})
    try:
        res = opener.open(req)
        print(f"Status: {res.status}")
    except urllib.error.HTTPError as e:
        print(f"HTTP Status: {e.code}")
        print("Location Header: " + str(e.headers.get("Location")))
        redirect_url = e.headers.get("Location")
        assert e.code == 307 or e.code == 302, f"Expected 307/302 redirect, got {e.code}"
        assert redirect_url is not None, "Location header is missing"
        assert "trycloudflare.com" not in redirect_url, f"Broken Cloudflare tunnel URL detected: {redirect_url}"
        assert "github.com/nexafotech/organized-Go-On" in redirect_url, f"Expected permanent GitHub URL, got {redirect_url}"
        print("--> PASSED: Clean HTTP 307 Redirect to permanent CDN asset!")

    # 4. Release ID download redirect check (/api/v1/app-updates/download/id/21)
    print("\n[TEST 4] Download Redirect by ID (/api/v1/app-updates/download/id/21)")
    req = urllib.request.Request(f"{BASE}/api/v1/app-updates/download/id/21", headers={"User-Agent": "Mozilla/5.0"})
    try:
        res = opener.open(req)
        print(f"Status: {res.status}")
    except urllib.error.HTTPError as e:
        print(f"HTTP Status: {e.code}")
        print("Location Header: " + str(e.headers.get("Location")))
        redirect_url = e.headers.get("Location")
        assert "github.com/nexafotech/organized-Go-On" in redirect_url, f"Expected GitHub URL, got {redirect_url}"
        print("--> PASSED: Release #21 download redirects cleanly to permanent CDN!")

    # 5. Invalid Release ID check
    print("\n[TEST 5] Invalid Release ID Check (id=9999)")
    try:
        req = urllib.request.Request(f"{BASE}/api/v1/app-updates/download/id/9999", headers={"User-Agent": "Mozilla/5.0"})
        urllib.request.urlopen(req, context=ctx)
        print("FAILED: Expected 404")
    except urllib.error.HTTPError as e:
        print(f"PASSED: Received HTTP {e.code} ({e.read().decode('utf-8')[:80]})")

    # 6. Full end-to-end APK streaming through the redirect
    print("\n[TEST 6] Follow Redirect & Stream Full Binary Artifact")
    t0 = time.time()
    req = urllib.request.Request(f"{BASE}/api/v1/app-updates/download/26", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, context=ctx) as res:
        final_url = res.geturl()
        print(f"Final URL: {final_url}")
        content_length = int(res.headers.get("Content-Length", 0))
        content_type = res.headers.get("Content-Type")
        print(f"Content-Length: {content_length} bytes ({content_length / (1024*1024):.2f} MB)")
        print(f"Content-Type: {content_type}")
        assert content_length == 75339229, f"Expected 75339229 bytes, got {content_length}"
        assert content_type == "application/vnd.android.package-archive"

        # Stream chunks and compute SHA-256
        sha = hashlib.sha256()
        downloaded = 0
        while True:
            chunk = res.read(1024 * 1024)
            if not chunk:
                break
            sha.update(chunk)
            downloaded += len(chunk)
        duration = time.time() - t0
        calc_hash = sha.hexdigest()
        print(f"Downloaded: {downloaded} bytes in {duration:.1f}s ({downloaded / (1024*1024*duration):.2f} MB/s)")
        print(f"Computed SHA-256: {calc_hash}")
        assert calc_hash == "de0683bc93fc230da29b8372cc62704eae8e4050ea7e762ad594f7b0b720d9dc", f"Hash mismatch: {calc_hash}"
        print("--> PASSED: 100% Binary match! APK is intact, correctly typed, and downloaded successfully!")

    print("\n" + "=" * 60)
    print("ALL TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)

if __name__ == "__main__":
    run_tests()
