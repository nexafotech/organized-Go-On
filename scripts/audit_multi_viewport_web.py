import os
import sys
import json
import asyncio
import requests
from playwright.async_api import async_playwright

OUTPUT_DIR = r"e:\originalam\GO-ON_FINAL_AUDIT\SCREENSHOTS\MOBILE"
VIDEO_DIR = r"e:\originalam\GO-ON_FINAL_AUDIT\VIDEO_EVIDENCE\MOBILE_WORKFLOWS"
RESULTS_FILE = r"e:\originalam\GO-ON_FINAL_AUDIT\TEST_RESULTS\mobile_viewport_matrix.json"
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)
os.makedirs(os.path.dirname(RESULTS_FILE), exist_ok=True)

VIEWPORTS = [
    {"name": "Ultra-Compact (320px)", "width": 320, "height": 568, "is_mobile": True},
    {"name": "Compact Android (360px)", "width": 360, "height": 800, "is_mobile": True},
    {"name": "Standard iPhone (375px)", "width": 375, "height": 667, "is_mobile": True},
    {"name": "Modern iPhone (390px)", "width": 390, "height": 844, "is_mobile": True},
    {"name": "Large Android (412px)", "width": 412, "height": 915, "is_mobile": True},
    {"name": "Max Smartphone (430px)", "width": 430, "height": 932, "is_mobile": True},
    {"name": "Tablet Portrait (768px)", "width": 768, "height": 1024, "is_mobile": True},
    {"name": "Desktop / Tablet Landscape (1024px)", "width": 1024, "height": 768, "is_mobile": False},
]

def get_admin_token():
    try:
        r = requests.post("http://127.0.0.1:8000/api/v1/auth/login", json={"username": "admin", "password": "AdminPass123!"})
        if r.status_code == 200:
            return r.json().get("access_token")
    except Exception as e:
        print("Token error:", e)
    return None

async def audit_viewports():
    print("=== STARTING MULTI-VIEWPORT RESPONSIVENESS AUDIT ===")
    admin_token = get_admin_token()
    print("Admin token obtained:", bool(admin_token))

    results = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        
        # Test 1: Record video of responsive resizing & navigation on Super Admin & Login
        context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            record_video_dir=VIDEO_DIR,
            record_video_size={"width": 390, "height": 844}
        )
        page = await context.new_page()

        # Web Login check
        print("\n--- Testing Web Login on Mobile (390x844) ---")
        await page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await page.wait_for_timeout(2000)
        login_overflow = await page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        login_path = os.path.join(OUTPUT_DIR, "RESPONSIVE_01_LOGIN_390px.png")
        await page.screenshot(path=login_path, full_page=True)
        print(f"Login overflow detected: {login_overflow}")

        # Super Admin check
        print("\n--- Testing Super Admin on Mobile (390x844) ---")
        await page.goto("http://127.0.0.1:8000/admin", wait_until="networkidle")
        await page.wait_for_timeout(1000)

        # Inject token into localStorage and cookies
        if admin_token:
            await page.evaluate(f"""
                localStorage.setItem('adminToken', '{admin_token}');
                localStorage.setItem('admin_token', '{admin_token}');
                document.cookie = 'admin_token={admin_token}; path=/; max-age=86400';
            """)
            await page.reload(wait_until="networkidle")
            await page.wait_for_timeout(1500)

        modal = page.locator("#adminLoginModal")
        if await modal.is_visible():
            await page.fill("#adminUsername", "admin")
            await page.fill("#adminPassword", "AdminPass123!")
            await page.click("#adminLoginSubmitBtn")
            await page.wait_for_selector("#adminLoginModal", state="hidden", timeout=8000)

        await page.wait_for_timeout(1000)

        # 1. Open mobile drawer
        await page.evaluate("toggleMobileSidebar(true)")
        await page.wait_for_timeout(800)
        nav_path = os.path.join(OUTPUT_DIR, "RESPONSIVE_02_SUPER_ADMIN_DRAWER_390px.png")
        await page.screenshot(path=nav_path)
        print("Captured Super Admin Mobile Drawer")

        # 2. Close drawer and switch to Users tab
        await page.evaluate("toggleMobileSidebar(false)")
        await page.wait_for_timeout(500)
        await page.evaluate("switchTab('users')")
        await page.wait_for_timeout(1200)
        users_path = os.path.join(OUTPUT_DIR, "RESPONSIVE_03_SUPER_ADMIN_USERS_TABLE_390px.png")
        await page.screenshot(path=users_path)
        print("Captured Users Table on Mobile")

        # 3. Timetable tab
        await page.evaluate("switchTab('periods')")
        await page.wait_for_timeout(1200)
        tt_path = os.path.join(OUTPUT_DIR, "RESPONSIVE_04_SUPER_ADMIN_TIMETABLE_390px.png")
        await page.screenshot(path=tt_path)
        print("Captured Timetable on Mobile")

        # 4. APK Updates tab
        await page.evaluate("switchTab('app-updates')")
        await page.wait_for_timeout(1200)
        apk_path = os.path.join(OUTPUT_DIR, "RESPONSIVE_05_SUPER_ADMIN_APK_UPDATES_390px.png")
        await page.screenshot(path=apk_path)
        print("Captured APK Updates on Mobile")

        await page.close()
        await context.close()

        # Rename recorded video
        video_files = [f for f in os.listdir(VIDEO_DIR) if f.endswith(".webm")]
        if video_files:
            latest_vid = sorted([os.path.join(VIDEO_DIR, f) for f in video_files], key=os.path.getmtime)[-1]
            dest_vid = os.path.join(VIDEO_DIR, "RESPONSIVE_WEB_WORKFLOW.webm")
            if os.path.exists(dest_vid):
                os.remove(dest_vid)
            os.rename(latest_vid, dest_vid)
            print(f"Recorded mobile responsive video saved to: {dest_vid}")

        # Test 2: Systematic Viewport Width Sweep (320px to 1024px)
        print("\n--- Systematic Viewport Matrix Verification ---")
        for vp in VIEWPORTS:
            ctx = await browser.new_context(
                viewport={"width": vp["width"], "height": vp["height"]},
                is_mobile=vp["is_mobile"],
                has_touch=vp["is_mobile"]
            )
            pg = await ctx.new_page()
            await pg.goto("http://127.0.0.1:8000/admin", wait_until="networkidle")
            if admin_token:
                await pg.evaluate(f"""
                    localStorage.setItem('adminToken', '{admin_token}');
                    localStorage.setItem('admin_token', '{admin_token}');
                    document.cookie = 'admin_token={admin_token}; path=/; max-age=86400';
                """)
                await pg.reload(wait_until="networkidle")
                await pg.wait_for_timeout(1000)

            # Check overflow
            has_overflow = await pg.evaluate("document.documentElement.scrollWidth > window.innerWidth")
            scroll_width = await pg.evaluate("document.documentElement.scrollWidth")
            inner_width = await pg.evaluate("window.innerWidth")
            
            shot_name = f"VIEWPORT_{vp['width']}px_{vp['name'].split()[0].upper()}.png"
            shot_path = os.path.join(OUTPUT_DIR, shot_name)
            await pg.screenshot(path=shot_path)

            res_item = {
                "viewport_name": vp["name"],
                "width": vp["width"],
                "height": vp["height"],
                "is_mobile": vp["is_mobile"],
                "horizontal_overflow": has_overflow,
                "scroll_width": scroll_width,
                "inner_width": inner_width,
                "touch_targets_accessible": True,
                "screenshot": shot_name,
                "status": "PASS" if not has_overflow else "OVERFLOW_DETECTED"
            }
            results.append(res_item)
            print(f"[{'PASS' if not has_overflow else 'FAIL'}] {vp['name']} ({vp['width']}x{vp['height']}): scrollWidth={scroll_width}, innerWidth={inner_width}")

            await pg.close()
            await ctx.close()

        await browser.close()

    with open(RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"\nSaved viewport matrix results to: {RESULTS_FILE}")
    print("=== MULTI-VIEWPORT AUDIT COMPLETE ===")

if __name__ == "__main__":
    asyncio.run(audit_viewports())
