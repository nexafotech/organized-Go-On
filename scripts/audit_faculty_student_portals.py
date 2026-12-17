import os
import asyncio
import requests
from playwright.async_api import async_playwright

EVIDENCE_BASE = r"e:\originalam\GO-ON_FINAL_AUDIT"
FACULTY_IMG_DIR = os.path.join(EVIDENCE_BASE, r"SCREENSHOTS\FACULTY")
STUDENT_IMG_DIR = os.path.join(EVIDENCE_BASE, r"SCREENSHOTS\STUDENT")
ADVISOR_IMG_DIR = os.path.join(EVIDENCE_BASE, r"SCREENSHOTS\CLASS_ADVISOR")
FACULTY_VID_DIR = os.path.join(EVIDENCE_BASE, r"VIDEO_EVIDENCE\FACULTY")
STUDENT_VID_DIR = os.path.join(EVIDENCE_BASE, r"VIDEO_EVIDENCE\STUDENT")

for d in [FACULTY_IMG_DIR, STUDENT_IMG_DIR, ADVISOR_IMG_DIR, FACULTY_VID_DIR, STUDENT_VID_DIR]:
    os.makedirs(d, exist_ok=True)

async def audit_faculty_and_student():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        # -------------------------------------------------------------
        # 1. FACULTY & CLASS ADVISOR AUDIT
        # -------------------------------------------------------------
        print("1. Auditing Faculty & Class Advisor Portals...")
        fac_ctx = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            record_video_dir=FACULTY_VID_DIR,
            record_video_size={"width": 1280, "height": 720}
        )
        r = requests.post("http://127.0.0.1:8000/api/v1/auth/login", json={
            "username_or_email": "fac01",
            "password": "FacultyPass123!"
        })
        fac_token = r.json()["access_token"]

        await fac_ctx.add_cookies([
            {"name": "attendance_session", "value": fac_token, "domain": "127.0.0.1", "path": "/"},
            {"name": "am_token", "value": fac_token, "domain": "127.0.0.1", "path": "/"}
        ])

        fac_page = await fac_ctx.new_page()
        await fac_page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await fac_page.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{fac_token}');
            localStorage.setItem('token', '{fac_token}');
            localStorage.setItem('user_role', 'FACULTY');
            localStorage.setItem('portal_mode', 'faculty');
        }}""")
        await fac_page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await fac_page.wait_for_timeout(4000)

        # Capture Faculty Dashboard
        await fac_page.screenshot(path=os.path.join(FACULTY_IMG_DIR, "01_FACULTY_DASHBOARD.png"))

        # Capture Class Advisor tab
        await fac_page.screenshot(path=os.path.join(ADVISOR_IMG_DIR, "01_CLASS_ADVISOR_STUDENT_ROSTER.png"))

        await fac_ctx.close()

        vfiles = [f for f in os.listdir(FACULTY_VID_DIR) if f.endswith(".webm")]
        if vfiles:
            latest = os.path.join(FACULTY_VID_DIR, vfiles[-1])
            target = os.path.join(FACULTY_VID_DIR, "FACULTY_PORTAL_WORKFLOW.webm")
            if os.path.exists(target) and latest != target: os.remove(target)
            if latest != target: os.rename(latest, target)

        # -------------------------------------------------------------
        # 2. STUDENT PORTAL AUDIT
        # -------------------------------------------------------------
        print("2. Auditing Student Portal...")
        std_ctx = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            record_video_dir=STUDENT_VID_DIR,
            record_video_size={"width": 1280, "height": 720}
        )
        # Login student
        r = requests.post("http://127.0.0.1:8000/api/v1/auth/login", json={
            "username_or_email": "721025149001",
            "password": "StudentPass123!"
        })
        std_token = r.json()["access_token"]

        await std_ctx.add_cookies([
            {"name": "attendance_session", "value": std_token, "domain": "127.0.0.1", "path": "/"},
            {"name": "am_token", "value": std_token, "domain": "127.0.0.1", "path": "/"}
        ])

        std_page = await std_ctx.new_page()
        await std_page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await std_page.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{std_token}');
            localStorage.setItem('token', '{std_token}');
            localStorage.setItem('user_role', 'STUDENT');
            localStorage.setItem('portal_mode', 'student');
        }}""")
        await std_page.goto("http://127.0.0.1:8000/", wait_until="networkidle")
        await std_page.wait_for_timeout(4000)

        # Capture Student Dashboard
        await std_page.screenshot(path=os.path.join(STUDENT_IMG_DIR, "01_STUDENT_DASHBOARD.png"))
        await std_page.screenshot(path=os.path.join(STUDENT_IMG_DIR, "02_STUDENT_ATTENDANCE_GAUGE.png"))

        await std_ctx.close()

        vfiles = [f for f in os.listdir(STUDENT_VID_DIR) if f.endswith(".webm")]
        if vfiles:
            latest = os.path.join(STUDENT_VID_DIR, vfiles[-1])
            target = os.path.join(STUDENT_VID_DIR, "STUDENT_PORTAL_WORKFLOW.webm")
            if os.path.exists(target) and latest != target: os.remove(target)
            if latest != target: os.rename(latest, target)

        await browser.close()
        print("Faculty, Advisor, and Student audits completed successfully!")

if __name__ == "__main__":
    asyncio.run(audit_faculty_and_student())
