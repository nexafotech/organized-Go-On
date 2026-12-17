import os
import asyncio
from playwright.async_api import async_playwright

EVIDENCE_BASE = r"e:\originalam\GO-ON_FINAL_AUDIT"
SCREENSHOT_DIR = os.path.join(EVIDENCE_BASE, r"SCREENSHOTS\SUPER_ADMIN")
VIDEO_DIR = os.path.join(EVIDENCE_BASE, r"VIDEO_EVIDENCE\SUPER_ADMIN")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)

TABS = [
    ("dashboard", "01_DASHBOARD_OVERVIEW.png"),
    ("students", "02_STUDENTS_MANAGEMENT.png"),
    ("faculty", "03_FACULTY_MANAGEMENT.png"),
    ("principal-management", "04_PRINCIPAL_MANAGEMENT.png"),
    ("hod-management", "05_HOD_MANAGEMENT.png"),
    ("users", "06_USERS_ROLES.png"),
    ("biometrics", "07_BIOMETRICS_PROFILES.png"),
    ("academic", "08_CLASSES_SUBJECTS.png"),
    ("timetable", "09_PERIODS_TIMETABLE.png"),
    ("assignments", "10_FACULTY_ASSIGNMENTS.png"),
    ("advisors", "11_CLASS_ADVISORS.png"),
    ("attendance", "12_ATTENDANCE_RECORDS.png"),
    ("sessions", "13_CLASS_SESSIONS.png"),
    ("faculty-accountability", "14_FACULTY_ACCOUNTABILITY.png"),
    ("bulk-import", "15_BULK_DATA_IMPORT.png"),
    ("notifications", "16_NOTIFICATIONS_CENTER.png"),
    ("support-tickets", "17_SUPPORT_HELPDESK.png"),
    ("password-control", "18_PASSWORD_SECURITY_MODE.png"),
    ("settings", "19_POLICY_SETTINGS.png"),
    ("audit", "20_SECURITY_AUDIT_TRAIL.png"),
    ("app-updates", "21_MOBILE_APK_UPDATES.png"),
]

async def audit_super_admin():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 900},
            record_video_dir=VIDEO_DIR,
            record_video_size={"width": 1280, "height": 720}
        )
        page = await context.new_page()

        print("1. Opening Super Admin Console...")
        await page.goto("http://127.0.0.1:8000/admin", wait_until="networkidle")
        await page.wait_for_timeout(1500)

        # Authenticate if modal is visible
        modal = page.locator("#adminLoginModal")
        if await modal.is_visible():
            print("Authenticating as Super Admin...")
            await page.fill("#adminUsername", "admin")
            await page.fill("#adminPassword", "AdminPass123!")
            await page.click("#adminLoginSubmitBtn")
            await page.wait_for_timeout(2500)

        # Iterate through every tab in the Super Admin Panel
        for tab_id, filename in TABS:
            print(f"Inspecting tab: {tab_id} -> {filename}")
            await page.evaluate(f"switchTab('{tab_id}')")
            await page.wait_for_timeout(2000)

            # Test interactions depending on the tab
            if tab_id == "dashboard":
                # Check refresh button
                refresh_btn = page.locator("button:has-text('Refresh')").first
                if await refresh_btn.is_visible():
                    await refresh_btn.click()
                    await page.wait_for_timeout(1000)

            elif tab_id == "students":
                # Test student search input
                search_input = page.locator("#studentSearch")
                if await search_input.is_visible():
                    await search_input.fill("7210")
                    await page.wait_for_timeout(500)
                    await search_input.fill("")
                    await page.wait_for_timeout(500)

            elif tab_id == "faculty":
                # Test faculty department filter
                dept_filter = page.locator("#facultyDeptFilter")
                if await dept_filter.is_visible():
                    await dept_filter.select_option(index=1)
                    await page.wait_for_timeout(500)
                    await dept_filter.select_option(index=0)
                    await page.wait_for_timeout(500)

            elif tab_id == "audit":
                # Test audit log refresh
                audit_refresh = page.locator("button[onclick='loadAuditLogs()']")
                if await audit_refresh.is_visible():
                    await audit_refresh.click()
                    await page.wait_for_timeout(1000)

            # Capture high-res screenshot
            out_path = os.path.join(SCREENSHOT_DIR, filename)
            await page.screenshot(path=out_path, full_page=False)

        # Test Export feature
        print("Testing Export button modal...")
        await page.evaluate("switchTab('students')")
        await page.wait_for_timeout(1000)
        export_pdf_btn = page.locator(".btn-export-action").first
        if await export_pdf_btn.is_visible():
            await export_pdf_btn.hover()
            await page.screenshot(path=os.path.join(SCREENSHOT_DIR, "22_EXPORT_OPERATIONS.png"))

        await context.close()
        await browser.close()

    # Find the recorded video and rename it to a clean name
    video_files = [f for f in os.listdir(VIDEO_DIR) if f.endswith(".webm")]
    if video_files:
        latest = os.path.join(VIDEO_DIR, video_files[-1])
        target_name = os.path.join(VIDEO_DIR, "SUPER_ADMIN_COMPLETE_WORKFLOW.webm")
        if os.path.exists(target_name) and latest != target_name:
            os.remove(target_name)
        if latest != target_name:
            os.rename(latest, target_name)
        print(f"Renamed video to: {target_name}")

    print(f"Super Admin Audit complete. {len(TABS)+1} screenshots and video saved.")

if __name__ == "__main__":
    asyncio.run(audit_super_admin())
