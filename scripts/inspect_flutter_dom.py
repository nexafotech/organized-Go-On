import asyncio
from playwright.async_api import async_playwright

async def inspect_dom():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            headless=True
        )
        page = await browser.new_page(viewport={"width": 1280, "height": 800})
        await page.goto("http://localhost:3000/", wait_until="domcontentloaded")
        await page.wait_for_timeout(4000)
        
        # Click username field
        await page.click("body", position={"x": 675, "y": 365})
        await page.wait_for_timeout(500)
        
        inputs = await page.evaluate("""() => {
            return Array.from(document.querySelectorAll('input, textarea')).map(el => ({
                tag: el.tagName,
                type: el.type,
                value: el.value,
                placeholder: el.placeholder,
                outer: el.outerHTML
            }));
        }""")
        print("Inputs after clicking field:", inputs)
        await browser.close()

asyncio.run(inspect_dom())
