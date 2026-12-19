import os
import asyncio
import requests
from playwright.async_api import async_playwright

EVIDENCE_BASE = r"e:\originalam\GO-ON_FINAL_AUDIT"
MOBILE_IMG_DIR = os.path.join(EVIDENCE_BASE, r"SCREENSHOTS\MOBILE")
MOBILE_VID_DIR = os.path.join(EVIDENCE_BASE, r"VIDEO_EVIDENCE\MOBILE_WORKFLOWS")
os.makedirs(MOBILE_IMG_DIR, exist_ok=True)
os.makedirs(MOBILE_VID_DIR, exist_ok=True)

async def audit_mobile():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        context = await browser.new_context(
            viewport={"width": 390, "height": 844},
            is_mobile=True,
            has_touch=True,
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.5 Mobile/15E148 Safari/604.1",
            record_video_dir=MOBILE_VID_DIR,
            record_video_size={"width": 720, "height": 1280}
        )
        page = await context.new_page()

        # 1. Mobile Login Screen
        print("1. Mobile Login Screen (390x844)...")
        await page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await page.wait_for_timeout(3500)
        await page.screenshot(path=os.path.join(MOBILE_IMG_DIR, "01_MOBILE_LOGIN_SCREEN.png"))

        # 2. Mobile Student Portal
        print("2. Mobile Student Portal...")
        r = requests.post("http://127.0.0.1:8000/api/v1/auth/login", json={
            "username_or_email": "721025149001",
            "password": "StudentPass123!"
        })
        std_token = r.json()["access_token"]
        await page.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{std_token}');
            localStorage.setItem('token', '{std_token}');
            localStorage.setItem('user_role', 'STUDENT');
            localStorage.setItem('portal_mode', 'student');
        }}""")
        await page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await page.wait_for_timeout(4000)
        await page.screenshot(path=os.path.join(MOBILE_IMG_DIR, "02_MOBILE_STUDENT_DASHBOARD.png"))

        # 3. Mobile Faculty Portal
        print("3. Mobile Faculty Portal...")
        r = requests.post("http://127.0.0.1:8000/api/v1/auth/login", json={
            "username_or_email": "fac01",
            "password": "FacultyPass123!"
        })
        fac_token = r.json()["access_token"]
        await page.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{fac_token}');
            localStorage.setItem('token', '{fac_token}');
            localStorage.setItem('user_role', 'FACULTY');
            localStorage.setItem('portal_mode', 'faculty');
        }}""")
        await page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await page.wait_for_timeout(4000)
        await page.screenshot(path=os.path.join(MOBILE_IMG_DIR, "03_MOBILE_FACULTY_DASHBOARD.png"))

        # 4. Mobile HOD Portal
        print("4. Mobile HOD Portal...")
        r = requests.post("http://127.0.0.1:8000/api/v1/auth/login", json={
            "username_or_email": "hod_cse",
            "password": "HodPass123!"
        })
        hod_token = r.json()["access_token"]
        await page.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{hod_token}');
            localStorage.setItem('token', '{hod_token}');
            localStorage.setItem('user_role', 'HOD');
            localStorage.setItem('portal_mode', 'hod');
        }}""")
        await page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await page.wait_for_timeout(4000)
        await page.screenshot(path=os.path.join(MOBILE_IMG_DIR, "04_MOBILE_HOD_DASHBOARD.png"))

        # 5. Mobile Principal Portal
        print("5. Mobile Principal Portal...")
        r = requests.post("http://127.0.0.1:8000/api/v1/auth/login", json={
            "username_or_email": "principal",
            "password": "PrincipalPass123!"
        })
        prin_token = r.json()["access_token"]
        await page.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{prin_token}');
            localStorage.setItem('token', '{prin_token}');
            localStorage.setItem('user_role', 'PRINCIPAL');
            localStorage.setItem('portal_mode', 'principal');
        }}""")
        await page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await page.wait_for_timeout(4000)
        await page.screenshot(path=os.path.join(MOBILE_IMG_DIR, "05_MOBILE_PRINCIPAL_DASHBOARD.png"))

        # 6. Vivo Viewport Optimization (393x851)
        print("6. Vivo Viewport (393x851)...")
        await page.set_viewport_size({"width": 393, "height": 851})
        await page.wait_for_timeout(1500)
        await page.screenshot(path=os.path.join(MOBILE_IMG_DIR, "06_MOBILE_VIVO_VIEWPORT.png"))

        await context.close()
        await browser.close()

        vfiles = [f for f in os.listdir(MOBILE_VID_DIR) if f.endswith(".webm")]
        if vfiles:
            latest = os.path.join(MOBILE_VID_DIR, vfiles[-1])
            target = os.path.join(MOBILE_VID_DIR, "MOBILE_VIEWPORT_WORKFLOW.webm")
            if os.path.exists(target) and latest != target: os.remove(target)
            if latest != target: os.rename(latest, target)

        print("Mobile viewports audit completed successfully!")

if __name__ == "__main__":
    asyncio.run(audit_mobile())
