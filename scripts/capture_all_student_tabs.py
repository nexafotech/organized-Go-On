import asyncio
import os
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"

STUDENT_ID = "721025149002"
STUDENT_PW = "PermStudentPass123!"

async def capture_all_tabs():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        print(f"Navigating to {CATALYST_WEB} ...")
        await page.goto(CATALYST_WEB, wait_until="load", timeout=45000)

        for i in range(30):
            await page.wait_for_timeout(1000)
            splash_visible = await page.evaluate("""() => {
                var s = document.getElementById('splash-loading');
                return s && s.style.display !== 'none' && s.style.opacity !== '0';
            }""")
            if not splash_visible:
                break

        await page.wait_for_timeout(4000)

        # Enter credentials
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(200)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_ID)
        await page.wait_for_timeout(200)

        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(200)
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
        await page.keyboard.type(STUDENT_PW)
        await page.wait_for_timeout(200)

        await page.click("body", position={"x": 709, "y": 455})
        print("Waiting for dashboard (10s)...")
        await page.wait_for_timeout(10000)

        # 1. Attendance Tab
        # Bottom bar buttons at y=746:
        # Dashboard: ~x=338
        # Attendance: ~x=446
        # Timetable: ~x=554
        # Profile: ~x=662
        # Let's inspect the exact positions of bottom nav in the screenshot:
        # Bottom nav bar pill starts at x=368 and ends at x=912 (width ~544).
        # Pill center is x=640.
        # There are 4 tabs equally spaced:
        # Tab 1: x = 368 + 68 = 436 (Dashboard)
        # Tab 2: x = 368 + 68 + 136 = 572 (Attendance)
        # Tab 3: x = 368 + 68 + 272 = 708 (Timetable)
        # Tab 4: x = 368 + 68 + 408 = 844 (Profile)
        
        print("Clicking Attendance tab at (572, 746)...")
        await page.click("body", position={"x": 572, "y": 746})
        await page.wait_for_timeout(3000)
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "catalyst_student_attendance_tab_verified.png"))

        print("Clicking Timetable tab at (708, 746)...")
        await page.click("body", position={"x": 708, "y": 746})
        await page.wait_for_timeout(3000)
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "catalyst_student_timetable_tab_verified.png"))

        print("Clicking Profile tab at (844, 746)...")
        await page.click("body", position={"x": 844, "y": 746})
        await page.wait_for_timeout(3000)
        await page.screenshot(path=os.path.join(ARTIFACT_DIR, "catalyst_student_profile_tab_verified.png"))

        print("All tabs captured!")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(capture_all_tabs())
