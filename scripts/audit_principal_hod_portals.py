import os
import asyncio
from playwright.async_api import async_playwright

EVIDENCE_BASE = r"e:\originalam\GO-ON_FINAL_AUDIT"
PRINCIPAL_IMG_DIR = os.path.join(EVIDENCE_BASE, r"SCREENSHOTS\PRINCIPAL")
HOD_IMG_DIR = os.path.join(EVIDENCE_BASE, r"SCREENSHOTS\HOD")
LOGIN_IMG_DIR = os.path.join(EVIDENCE_BASE, r"SCREENSHOTS\BEFORE_AFTER")
PRINCIPAL_VID_DIR = os.path.join(EVIDENCE_BASE, r"VIDEO_EVIDENCE\PRINCIPAL")
HOD_VID_DIR = os.path.join(EVIDENCE_BASE, r"VIDEO_EVIDENCE\HOD")
LOGIN_VID_DIR = os.path.join(EVIDENCE_BASE, r"VIDEO_EVIDENCE\LOGIN")

for d in [PRINCIPAL_IMG_DIR, HOD_IMG_DIR, LOGIN_IMG_DIR, PRINCIPAL_VID_DIR, HOD_VID_DIR, LOGIN_VID_DIR]:
    os.makedirs(d, exist_ok=True)

async def audit_login_and_portals():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        # -------------------------------------------------------------
        # 1. LOGIN SCREEN AUDIT & VIDEO
        # -------------------------------------------------------------
        print("1. Auditing Web Login Page...")
        login_ctx = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            record_video_dir=LOGIN_VID_DIR,
            record_video_size={"width": 1280, "height": 720}
        )
        login_page = await login_ctx.new_page()
        await login_page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await login_page.wait_for_timeout(3000)

        # Capture Login UI
        await login_page.screenshot(path=os.path.join(LOGIN_IMG_DIR, "01_WEB_LOGIN_PAGE.png"))
        await login_ctx.close()

        # Rename login video
        vfiles = [f for f in os.listdir(LOGIN_VID_DIR) if f.endswith(".webm")]
        if vfiles:
            latest = os.path.join(LOGIN_VID_DIR, vfiles[-1])
            target = os.path.join(LOGIN_VID_DIR, "LOGIN_WORKFLOW.webm")
            if os.path.exists(target) and latest != target: os.remove(target)
            if latest != target: os.rename(latest, target)

        # -------------------------------------------------------------
        # 2. PRINCIPAL PORTAL AUDIT & VIDEO
        # -------------------------------------------------------------
        print("2. Auditing Principal Portal...")
        prin_ctx = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            record_video_dir=PRINCIPAL_VID_DIR,
            record_video_size={"width": 1280, "height": 720}
        )
        # Pre-seed principal token in cookies and local storage
        import requests
        r = requests.post("http://127.0.0.1:8000/api/v1/auth/login", json={
            "username_or_email": "principal",
            "password": "PrincipalPass123!"
        })
        prin_token = r.json()["access_token"]

        await prin_ctx.add_cookies([
            {"name": "attendance_session", "value": prin_token, "domain": "127.0.0.1", "path": "/"},
            {"name": "am_token", "value": prin_token, "domain": "127.0.0.1", "path": "/"}
        ])

        prin_page = await prin_ctx.new_page()
        await prin_page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await prin_page.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{prin_token}');
            localStorage.setItem('token', '{prin_token}');
            localStorage.setItem('user_role', 'PRINCIPAL');
            localStorage.setItem('portal_mode', 'principal');
        }}""")
        await prin_page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await prin_page.wait_for_timeout(4000)

        # Capture Principal Dashboard Light
        await prin_page.screenshot(path=os.path.join(PRINCIPAL_IMG_DIR, "01_PRINCIPAL_DASHBOARD_LIGHT.png"))

        # Toggle Dark mode if available or switch theme
        await prin_page.evaluate("() => { try { localStorage.setItem('theme_mode', 'dark'); window.dispatchEvent(new Event('storage')); } catch(e){} }")
        await prin_page.wait_for_timeout(1500)
        await prin_page.screenshot(path=os.path.join(PRINCIPAL_IMG_DIR, "02_PRINCIPAL_DASHBOARD_DARK.png"))

        await prin_ctx.close()

        vfiles = [f for f in os.listdir(PRINCIPAL_VID_DIR) if f.endswith(".webm")]
        if vfiles:
            latest = os.path.join(PRINCIPAL_VID_DIR, vfiles[-1])
            target = os.path.join(PRINCIPAL_VID_DIR, "PRINCIPAL_PORTAL_WORKFLOW.webm")
            if os.path.exists(target) and latest != target: os.remove(target)
            if latest != target: os.rename(latest, target)

        # -------------------------------------------------------------
        # 3. HOD PORTAL AUDIT & VIDEO
        # -------------------------------------------------------------
        print("3. Auditing HOD Portal...")
        hod_ctx = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            record_video_dir=HOD_VID_DIR,
            record_video_size={"width": 1280, "height": 720}
        )
        r = requests.post("http://127.0.0.1:8000/api/v1/auth/login", json={
            "username_or_email": "hod_cse",
            "password": "HodPass123!"
        })
        hod_token = r.json()["access_token"]

        await hod_ctx.add_cookies([
            {"name": "attendance_session", "value": hod_token, "domain": "127.0.0.1", "path": "/"},
            {"name": "am_token", "value": hod_token, "domain": "127.0.0.1", "path": "/"}
        ])

        hod_page = await hod_ctx.new_page()
        await hod_page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await hod_page.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{hod_token}');
            localStorage.setItem('token', '{hod_token}');
            localStorage.setItem('user_role', 'HOD');
            localStorage.setItem('portal_mode', 'hod');
        }}""")
        await hod_page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await hod_page.wait_for_timeout(4000)

        # Capture HOD Dashboard Light
        await hod_page.screenshot(path=os.path.join(HOD_IMG_DIR, "01_HOD_DASHBOARD_LIGHT.png"))

        # Switch Theme Dark
        await hod_page.evaluate("() => { try { localStorage.setItem('theme_mode', 'dark'); window.dispatchEvent(new Event('storage')); } catch(e){} }")
        await hod_page.wait_for_timeout(1500)
        await hod_page.screenshot(path=os.path.join(HOD_IMG_DIR, "02_HOD_DASHBOARD_DARK.png"))

        await hod_ctx.close()

        vfiles = [f for f in os.listdir(HOD_VID_DIR) if f.endswith(".webm")]
        if vfiles:
            latest = os.path.join(HOD_VID_DIR, vfiles[-1])
            target = os.path.join(HOD_VID_DIR, "HOD_PORTAL_WORKFLOW.webm")
            if os.path.exists(target) and latest != target: os.remove(target)
            if latest != target: os.rename(latest, target)

        await browser.close()
        print("Login, Principal, and HOD audits completed successfully!")

if __name__ == "__main__":
    asyncio.run(audit_login_and_portals())
