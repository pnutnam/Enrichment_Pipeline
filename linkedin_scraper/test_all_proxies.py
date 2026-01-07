import asyncio
import aiohttp
from playwright.async_api import async_playwright

PROXY_FILE = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper/proxyscrape_premium_http_proxies.txt.disabled'
RESULTS_FILE = 'proxy_test_results.txt'
TARGET_URL = 'https://www.google.com'
CONCURRENCY = 5  # Test 5 at a time

async def test_proxy(sem, browser, proxy_addr):
    async with sem:
        page = None
        context = None
        try:
            print(f"Testing {proxy_addr}...")
            context = await browser.new_context(
                proxy={"server": f"http://{proxy_addr}"},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            page = await context.new_page()
            
            # fast timeout
            await page.goto(TARGET_URL, timeout=10000) 
            title = await page.title()
            
            if "Google" in title:
                print(f"✅ SUCCESS: {proxy_addr}")
                return (proxy_addr, True)
            else:
                print(f"⚠️ LOADED BUT TITLE MISMATCH: {proxy_addr} ({title})")
                return (proxy_addr, False)
                
        except Exception as e:
            # print(f"❌ FAILED: {proxy_addr} - {str(e)[:50]}...")
            return (proxy_addr, False)
        finally:
            if page: await page.close()
            if context: await context.close()

async def main():
    # Load proxies
    with open(PROXY_FILE, 'r') as f:
        proxies = [l.strip() for l in f if l.strip()]
    
    print(f"Loaded {len(proxies)} proxies. Starting test with concurrency {CONCURRENCY}...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        
        sem = asyncio.Semaphore(CONCURRENCY)
        tasks = [test_proxy(sem, browser, proxy) for proxy in proxies]
        results = await asyncio.gather(*tasks)
        
        await browser.close()
    
    # Analyze
    working = [r[0] for r in results if r[1]]
    print(f"\n--- FINAL RESULTS ---\nTotal: {len(results)}\nWorking: {len(working)}\nFailed: {len(results) - len(working)}")
    
    with open(RESULTS_FILE, 'w') as f:
        f.write(f"Working Proxies ({len(working)}/{len(results)}):\n")
        for p in working:
            f.write(f"{p}\n")
    
    if working:
        print(f"Saved working proxies to {RESULTS_FILE}")
    else:
        print("No working proxies found.")

if __name__ == "__main__":
    asyncio.run(main())
