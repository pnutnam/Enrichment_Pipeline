import asyncio
from playwright.async_api import async_playwright

async def test_ddg():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            print("Navigating to DDG...")
            await page.goto("https://duckduckgo.com/?q=test", timeout=15000)
            title = await page.title()
            print(f"Title: {title}")
            await page.screenshot(path="debug_ddg.png")
            print("Screenshot saved.")
        except Exception as e:
            print(f"Error: {e}")
        await browser.close()

if __name__ == "__main__":
    asyncio.run(test_ddg())
