import asyncio
import json
import httpx
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def get_hod_auth(username, password):
    resp = httpx.post(
        "http://127.0.0.1:8000/api/v1/auth/login",
        json={"username_or_email": username, "password": password}
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Login failed: {resp.status_code} {resp.text}")
    token = resp.json()["access_token"]
    
    # fetch /me
    me_resp = httpx.get("http://127.0.0.1:8000/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    return token, me_resp.json()

async def render_hod_dashboard(username, password, prefix):
    token, user_data = get_hod_auth(username, password)
    print(f"\nObtained token for {username}: role={user_data.get('role')}, dept={user_data.get('department')}")
    
    user_json = json.dumps(user_data)
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        
        # Inject into localStorage
        await context.add_init_script(f"""
            localStorage.setItem('flutter.pref_backup_auth_token', {json.dumps(token)});
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_cached_user', {json.dumps(user_json)});
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('flutter.pref_custom_backend_url', 'http://localhost:3000');
        """)
        
        page = await context.new_page()
        page.on("console", lambda m: print(f"[{m.type}]: {m.text}"))
        
        print("Navigating to http://localhost:3000/ ...")
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        print("Waiting for Flutter Web HOD Portal to render...")
        await page.wait_for_timeout(7000)
        
        ss_path = f"{ARTIFACT_DIR}/{prefix}_portal_live.png"
        await page.screenshot(path=ss_path)
        print(f"Captured {ss_path}")
        await browser.close()

async def main():
    await render_hod_dashboard("hod_cse", "HodPass123!", "hod_cse")
    await render_hod_dashboard("mathu", "12345678", "mathu")

asyncio.run(main())
