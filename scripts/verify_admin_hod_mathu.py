import asyncio
import httpx
from playwright.async_api import async_playwright

def get_admin_token():
    resp = httpx.post(
        "http://127.0.0.1:8000/api/v1/auth/login",
        json={"username_or_email": "admin", "password": "AdminPass123!"}
    )
    return resp.json()["access_token"]

async def main():
    token = get_admin_token()
    print("Obtained admin token.")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport={"width": 1440, "height": 900})
        await context.add_cookies([
            {"name": "am_token", "value": token, "domain": "localhost", "path": "/"},
            {"name": "attendance_session", "value": token, "domain": "localhost", "path": "/"}
        ])
        await context.add_init_script(f"""
            localStorage.setItem('access_token', '{token}');
            localStorage.setItem('token', '{token}');
            localStorage.setItem('go_on_admin_token', '{token}');
        """)
        
        page = await context.new_page()
        await page.goto("http://localhost:3000/admin", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        
        # Click HOD accounts tab
        print("Navigating to HOD tab...")
        nav_btn = page.locator("button.nav-item[data-tab='hod-management']")
        await nav_btn.click()
        await page.wait_for_timeout(1500)
        
        rows = await page.locator("#hodAccountsTable tbody tr").all_inner_texts()
        print(f"HOD rows count: {len(rows)}")
        for r in rows:
            print("  HOD Row:", r.replace("\n", " | "))
            
        await page.screenshot(path="C:/Users/rethi/.gemini/antigravity/brain/fbed05d6-f141-46d9-97ce-3aace19c6b2d/admin_hod_tab_mathu_fixed.png")
        print("Screenshot saved to admin_hod_tab_mathu_fixed.png")
        await browser.close()

asyncio.run(main())
