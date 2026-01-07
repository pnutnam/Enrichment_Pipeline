
import asyncio
import random
import os
from pathlib import Path
from playwright.async_api import async_playwright

PROXY_FILE = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper/proxyscrape_premium_http_proxies.txt'
USERNAME = 'pnutnam3@gmail.com'
PASSWORD = 'DYR.jqg0axv9jzk*rbt'
TARGET_URL = 'https://www.linkedin.com/in/jane-miller-161a5a13/'

async def main():
    # Load proxies
    with open(PROXY_FILE, 'r') as f:
        proxies = [line.strip() for line in f if line.strip()]

    print(f"Loaded {len(proxies)} proxies.")
    
    proxy_address = random.choice(proxies)
    print(f"Using proxy: {proxy_address}")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True, # Use headless=False to debug visually if needed, but user mode is usually headless
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-infobars',
                '--window-position=0,0',
                '--ignore-certifcate-errors',
                '--ignore-certifcate-errors-spki-list',
                '--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            ]
        )
        
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            java_script_enabled=True,
            proxy={"server": f"http://{proxy_address}"}
        )
        
        # Stealth
        await context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        
        page = await context.new_page()
        
        try:
            print("Navigating to Login...")
            await page.goto("https://www.linkedin.com/login", timeout=30000)
            
            # Login
            await page.fill('#username', USERNAME)
            await page.fill('#password', PASSWORD)
            await page.click('button[type="submit"]')
            
            print("Submitted credentials, waiting for navigation...")
            await page.wait_for_load_state('networkidle')
            
            # Check if login succeeded (check for 'feed' or 'nav')
            # Simply try going to the target profile now
            print(f"Navigating to target: {TARGET_URL}")
            await page.goto(TARGET_URL, timeout=30000)
            await page.wait_for_load_state('domcontentloaded')
            
            # Take debug screenshot
            await page.screenshot(path='debug_jane_miller.png')
            
            # Extract basic data
            # Name: h1.text-heading-xlarge (usually)
            # Headline: .text-body-medium.break-words
            
            try:
                name = await page.locator('h1').first.inner_text()
                headline = await page.locator('.text-body-medium.break-words').first.inner_text()
                
                print(f"EXTRACTED NAME: {name}")
                print(f"EXTRACTED TITLE/HEADLINE: {headline}")
                
            except Exception as e:
                print(f"Extraction failed: {e}")
                print("Dumping Page Text for debugging:")
                text = await page.inner_text('body')
                print(text[:500]) # First 500 chars
            
        except Exception as e:
            print(f"Error: {e}")
            await page.screenshot(path='debug_error.png')
            
        finally:
            await browser.close()

if __name__ == "__main__":
    asyncio.run(main())
