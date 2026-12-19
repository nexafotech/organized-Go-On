import asyncio
import os
from playwright.async_api import async_playwright

WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

async def capture_live_baseline():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )

        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        console_logs = []
        page.on("console", lambda m: console_logs.append(f"[{m.type}]: {m.text}"))

        print("[Desktop] Loading login page...")
        await page.goto(f"{WEB_URL}/", wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)

        # 1. Click username field at (709, 291)
        print("Clicking username field at (709, 291)...")
        await page.click("body", position={"x": 709, "y": 291})
        await page.wait_for_timeout(300)
        await page.keyboard.type("principal")
        await page.wait_for_timeout(300)

        # 2. Click password field at (709, 353)
        print("Clicking password field at (709, 353)...")
        await page.click("body", position={"x": 709, "y": 353})
        await page.wait_for_timeout(300)
        await page.keyboard.type("12345678")
        await page.wait_for_timeout(300)

        # 3. Click Sign In button at (709, 455)
        print("Clicking Sign In button at (709, 455)...")
        await page.click("body", position={"x": 709, "y": 455})

        print("Waiting for Principal Dashboard to load...")
        await page.wait_for_timeout(8000)

        # 1. Overview Tab
        await page.screenshot(path=f"{ARTIFACT_DIR}/principal_baseline_live_overview_dark.png")
        print("Saved principal_baseline_live_overview_dark.png")

        # 2. Departments Tab
        # In header tabs at y=95: Overview is ~x=35, Departments is ~x=105, Attendance is ~x=185, Reports is ~x=255
        print("Clicking Departments tab at (105, 95)...")
        await page.click("body", position={"x": 105, "y": 95})
        await page.wait_for_timeout(3000)
        await page.screenshot(path=f"{ARTIFACT_DIR}/principal_baseline_live_departments_collapsed.png")
        print("Saved principal_baseline_live_departments_collapsed.png")

        # Click to expand first department card at (300, 180)
        print("Clicking department card to expand at (300, 180)...")
        await page.click("body", position={"x": 300, "y": 180})
        await page.wait_for_timeout(2000)
        await page.screenshot(path=f"{ARTIFACT_DIR}/principal_baseline_live_departments_expanded.png")
        print("Saved principal_baseline_live_departments_expanded.png")

        # 3. Attendance Tab
        print("Clicking Attendance tab at (185, 95)...")
        await page.click("body", position={"x": 185, "y": 95})
        await page.wait_for_timeout(3000)
        await page.screenshot(path=f"{ARTIFACT_DIR}/principal_baseline_live_attendance_desktop.png")
        print("Saved principal_baseline_live_attendance_desktop.png")

        # 4. Reports Tab
        print("Clicking Reports tab at (255, 95)...")
        await page.click("body", position={"x": 255, "y": 95})
        await page.wait_for_timeout(3000)
        await page.screenshot(path=f"{ARTIFACT_DIR}/principal_baseline_live_reports_desktop.png")
        print("Saved principal_baseline_live_reports_desktop.png")

        await browser.close()
        print("Baseline screenshots captured!")

asyncio.run(capture_live_baseline())
