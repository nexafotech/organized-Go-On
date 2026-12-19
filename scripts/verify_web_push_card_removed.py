import asyncio
import os
import sys
import httpx
from playwright.async_api import async_playwright

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
APPSAIL_BACKEND = "https://go-on-backend-50047183810.development.catalystappsail.in"
CATALYST_WEB = "https://go-on-60091639007.development.catalystserverless.in/app/"

ROLES_TO_VERIFY = [
    {
        "role": "student",
        "username": "721025149002",
        "password": "PermStudentPass123!",
        "screenshot_name": "catalyst_student_dashboard_no_push_card.png"
    },
    {
        "role": "faculty",
        "username": "fac01",
        "password": "FacultyPass123!",
        "screenshot_name": "catalyst_faculty_dashboard_no_push_card.png"
    }
]

async def verify_dashboards():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        
        for role_info in ROLES_TO_VERIFY:
            role = role_info["role"]
            username = role_info["username"]
            password = role_info["password"]
            ss_name = role_info["screenshot_name"]
            
            print(f"\n==========================================")
            print(f"Verifying {role.upper()} ({username})...")
            print(f"==========================================")
            
            context = await browser.new_context(viewport={"width": 1280, "height": 850})
            page = await context.new_page()
            
            # Clear localStorage before each test
            print(f"Navigating to {CATALYST_WEB} ...")
            await page.goto(CATALYST_WEB, wait_until="domcontentloaded")
            
            for i in range(25):
                await page.wait_for_timeout(1000)
                splash_gone = await page.evaluate("""() => {
                    var s = document.getElementById('splash-loading');
                    return !s || s.style.opacity === '0' || s.style.display === 'none';
                }""")
                if splash_gone:
                    print(f"Splash dismissed in ~{i+1}s.")
                    break
                    
            await page.wait_for_timeout(3500)
            
            # Fill credentials
            print("Entering credentials...")
            await page.keyboard.press("Tab")
            await page.wait_for_timeout(300)
            await page.keyboard.type(username, delay=40)
            await page.wait_for_timeout(300)
            await page.keyboard.press("Tab")
            await page.wait_for_timeout(300)
            await page.keyboard.type(password, delay=40)
            await page.wait_for_timeout(300)
            
            print("Submitting login form (Enter)...")
            await page.keyboard.press("Enter")
            
            print("Waiting for dashboard to render...")
            await page.wait_for_timeout(6000)
            
            screenshot_path = os.path.join(ARTIFACT_DIR, ss_name)
            await page.screenshot(path=screenshot_path, full_page=False)
            print(f"Captured screenshot at {screenshot_path}")
            
            # Check DOM for any 'Stay updated with Go-On' text
            has_push_text = await page.evaluate("""() => {
                var text = document.body.innerText || '';
                return text.includes('Stay updated with Go-On') || text.includes('Enable Notifications');
            }""")
            print(f"Push notification card text found in DOM: {has_push_text}")
            
            await context.close()
            
        await browser.close()
        print("\nAll role verifications complete!")

if __name__ == "__main__":
    asyncio.run(verify_dashboards())
