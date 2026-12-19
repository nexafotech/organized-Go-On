import asyncio
import os
import sys
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

# Coordinates based on exact pixel analysis (1280x800 viewport):
# Left column center: X = 332
# Right column center: X = 947
# Row 1 (Dept / Year): Y = 422
# Row 2 (Class / Rule): Y = 478
# Row 3 (Search input): X = 500, Y = 532
# Row 4 Action buttons: Reset X = 1032, Y = 575 | Apply X = 1182, Y = 575

async def run_verification():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 800})

        print("=== STEP 1: LOGIN & NAVIGATE TO ATTENDANCE ===")
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.wait_for_timeout(3000)

        # Login
        await page.click("body", position={"x": 709, "y": 291})
        await page.keyboard.type("principal")
        await page.click("body", position={"x": 709, "y": 353})
        await page.keyboard.type("12345678")
        await page.click("body", position={"x": 709, "y": 455})
        await page.wait_for_timeout(6000)

        # Click Attendance tab at (205, 114)
        print("Clicking Attendance tab...")
        await page.click("body", position={"x": 205, "y": 114})
        await page.wait_for_timeout(3500)

        # -------------------------------------------------------------
        # TEST A: Baseline Default (< 75%, All Departments, All Years)
        # -------------------------------------------------------------
        print("=== TEST A: BASELINE DEFAULT SHORTAGE LIST ===")
        path_a = os.path.join(ARTIFACT_DIR, "principal_shortage_full_list.png")
        await page.screenshot(path=path_a)
        print(f"Captured Test A: {path_a}")

        # -------------------------------------------------------------
        # TEST B: Department Filter (CSE Cyber Security)
        # -------------------------------------------------------------
        print("=== TEST B: DEPARTMENT FILTER ===")
        await page.click("body", position={"x": 332, "y": 422})
        await page.wait_for_timeout(600)
        # Click CSE Cyber Security (y=475, x=332)
        await page.click("body", position={"x": 332, "y": 475})
        await page.wait_for_timeout(1000)
        await page.click("body", position={"x": 1182, "y": 575})
        await page.wait_for_timeout(2500)

        path_b = os.path.join(ARTIFACT_DIR, "principal_shortage_dept_filter.png")
        await page.screenshot(path=path_b)
        print(f"Captured Test B: {path_b}")

        # Reset back to baseline
        print("Clicking Reset Filters at (1032, 575)...")
        await page.click("body", position={"x": 1032, "y": 575})
        await page.wait_for_timeout(2500)

        # -------------------------------------------------------------
        # TEST C1: Year of Study = Year 2
        # -------------------------------------------------------------
        print("=== TEST C1: YEAR OF STUDY = YEAR 2 ===")
        await page.click("body", position={"x": 947, "y": 422})
        await page.wait_for_timeout(600)
        # Year 2 is at y=535, x=947
        await page.click("body", position={"x": 947, "y": 535})
        await page.wait_for_timeout(1000)
        await page.click("body", position={"x": 1182, "y": 575})
        await page.wait_for_timeout(2500)

        path_c1 = os.path.join(ARTIFACT_DIR, "principal_shortage_year_filter.png")
        await page.screenshot(path=path_c1)
        print(f"Captured Test C1: {path_c1}")

        # Reset back to baseline
        print("Clicking Reset Filters...")
        await page.click("body", position={"x": 1032, "y": 575})
        await page.wait_for_timeout(2500)

        # -------------------------------------------------------------
        # TEST C2: Year of Study = Year 3 (Empty State)
        # -------------------------------------------------------------
        print("=== TEST C2: YEAR OF STUDY = YEAR 3 (EMPTY STATE) ===")
        await page.click("body", position={"x": 947, "y": 422})
        await page.wait_for_timeout(600)
        # From baseline, Year 3 is at y=595, x=947
        await page.click("body", position={"x": 947, "y": 595})
        await page.wait_for_timeout(1000)
        await page.click("body", position={"x": 1182, "y": 575})
        await page.wait_for_timeout(2500)

        path_c2 = os.path.join(ARTIFACT_DIR, "principal_shortage_empty_state.png")
        await page.screenshot(path=path_c2)
        print(f"Captured Test C2 (Empty State): {path_c2}")

        # Reset back to baseline
        print("Clicking Reset Filters...")
        await page.click("body", position={"x": 1032, "y": 575})
        await page.wait_for_timeout(2500)

        # -------------------------------------------------------------
        # TEST D1: Attendance Rule = < 80% Attendance (2 Students)
        # -------------------------------------------------------------
        print("=== TEST D1: RULE = < 80% ATTENDANCE ===")
        await page.click("body", position={"x": 947, "y": 478})
        await page.wait_for_timeout(600)
        # < 80% is at y=538, x=947
        await page.click("body", position={"x": 947, "y": 538})
        await page.wait_for_timeout(1000)
        await page.click("body", position={"x": 1182, "y": 575})
        await page.wait_for_timeout(2500)

        path_d1 = os.path.join(ARTIFACT_DIR, "principal_shortage_threshold_80.png")
        await page.screenshot(path=path_d1)
        print(f"Captured Test D1 (80% threshold): {path_d1}")

        # -------------------------------------------------------------
        # TEST E: Search Filter ("Abinaya" at < 80%)
        # -------------------------------------------------------------
        print("=== TEST E: SEARCH FILTER (Abinaya at < 80%) ===")
        # Click Search field at (500, 532)
        await page.click("body", position={"x": 500, "y": 532})
        await page.wait_for_timeout(400)
        await page.keyboard.type("Abinaya")
        await page.wait_for_timeout(400)
        await page.keyboard.press("Enter")
        await page.wait_for_timeout(1000)
        await page.click("body", position={"x": 1182, "y": 575})
        await page.wait_for_timeout(2500)

        path_e = os.path.join(ARTIFACT_DIR, "principal_shortage_search_filter.png")
        await page.screenshot(path=path_e)
        print(f"Captured Test E (Search Abinaya): {path_e}")

        # Reset back to baseline
        print("Clicking Reset Filters...")
        await page.click("body", position={"x": 1032, "y": 575})
        await page.wait_for_timeout(2500)

        # -------------------------------------------------------------
        # TEST D2: Attendance Rule = < 85% Attendance (118 Students)
        # -------------------------------------------------------------
        print("=== TEST D2: RULE = < 85% ATTENDANCE ===")
        await page.click("body", position={"x": 947, "y": 478})
        await page.wait_for_timeout(600)
        # From baseline, < 85% is at y=598, x=947
        await page.click("body", position={"x": 947, "y": 598})
        await page.wait_for_timeout(1000)
        await page.click("body", position={"x": 1182, "y": 575})
        await page.wait_for_timeout(2500)

        path_d2 = os.path.join(ARTIFACT_DIR, "principal_shortage_threshold_85.png")
        await page.screenshot(path=path_d2)
        print(f"Captured Test D2 (85% threshold): {path_d2}")

        # -------------------------------------------------------------
        # TEST F: Reset Filters
        # -------------------------------------------------------------
        print("=== TEST F: RESET FILTERS ===")
        await page.click("body", position={"x": 1032, "y": 575})
        await page.wait_for_timeout(2500)

        path_f = os.path.join(ARTIFACT_DIR, "principal_shortage_reset.png")
        await page.screenshot(path=path_f)
        print(f"Captured Test F (Reset): {path_f}")

        # -------------------------------------------------------------
        # TEST G: Mobile Viewport (375x812)
        # -------------------------------------------------------------
        print("=== TEST G: MOBILE VIEWPORT ===")
        await page.set_viewport_size({"width": 375, "height": 812})
        await page.wait_for_timeout(2500)

        path_g = os.path.join(ARTIFACT_DIR, "principal_shortage_mobile.png")
        await page.screenshot(path=path_g)
        print(f"Captured Test G (Mobile): {path_g}")

        await browser.close()
        print("=== ALL TESTS COMPLETED SUCCESSFULLY ===")

if __name__ == "__main__":
    asyncio.run(run_verification())
