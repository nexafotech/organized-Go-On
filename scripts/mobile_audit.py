import asyncio
import json
import os
import httpx
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
BASE_URL = "https://go-on-60091639007.development.catalystserverless.in/app/"
API_URL = "https://go-on-backend-50047183810.development.catalystappsail.in"

async def get_token_and_user(username, password):
    async with httpx.AsyncClient() as client:
        res = await client.post(f"{API_URL}/api/v1/auth/login", json={"username": username, "password": password})
        if res.status_code != 200:
            res = await client.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": username, "password": password})
        if res.status_code != 200:
            raise RuntimeError(f"Login failed for {username}: {res.status_code} {res.text}")
        data = res.json()
        token = data["access_token"]
        me_res = await client.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        user_data = me_res.json()
        return token, user_data

async def capture_mobile(username, password, role_name):
    token, user_data = await get_token_and_user(username, password)
    user_json = json.dumps(user_data)
    print(f"Captured auth for {username} ({role_name})")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        # Mobile viewport (iPhone 14 / modern Android: 390 x 844)
        context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=2.0
        )

        await context.add_init_script(f"""
            localStorage.setItem('flutter.pref_backup_auth_token', {json.dumps(token)});
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_cached_user', {json.dumps(user_json)});
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        """)

        page = await context.new_page()
        print(f"Loading mobile page for {role_name}...")
        await page.goto(BASE_URL, wait_until="commit", timeout=60000)
        await page.wait_for_selector("#splash-loading", state="detached", timeout=60000)
        print("Waiting 12s for Flutter to fully render mobile layout...")
        await asyncio.sleep(12)

        out_path = os.path.join(ARTIFACT_DIR, f"mobile_audit_{role_name.lower()}.png")
        await page.screenshot(path=out_path)
        print(f"Saved {out_path}")
        await browser.close()

async def main():
    await capture_mobile("principal", "12345678", "Principal")
    await capture_mobile("hod_cse", "HodPass123!", "HOD")

if __name__ == "__main__":
    asyncio.run(main())
