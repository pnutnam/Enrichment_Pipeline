import asyncio
import aiohttp
import time
from pathlib import Path

PROXY_FILE = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper/proxyscrape_premium_http_proxies.txt')
TEST_URL = 'https://duckduckgo.com/?q=test'
TIMEOUT = 10

async def test_proxy(session, proxy):
    proxy_url = f"http://{proxy}"
    start = time.time()
    try:
        async with session.get(TEST_URL, proxy=proxy_url, timeout=TIMEOUT) as response:
            if response.status == 200:
                # Read a bit to ensure it's not a block page if possible (DDG status 200 usually ok, but content matters)
                text = await response.text()
                if "DuckDuckGo" in text:
                    duration = time.time() - start
                    print(f"PASS: {proxy} ({duration:.2f}s)")
                    return proxy
    except Exception:
        pass
    print(f"FAIL: {proxy}")
    return None

async def main():
    if not PROXY_FILE.exists():
        print("Proxy file not found.")
        return

    with open(PROXY_FILE, 'r') as f:
        proxies = [line.strip() for line in f if line.strip()]

    print(f"Testing {len(proxies)} proxies against {TEST_URL}...")
    
    working_proxies = []
    async with aiohttp.ClientSession() as session:
        tasks = [test_proxy(session, proxy) for proxy in proxies]
        results = await asyncio.gather(*tasks)
        working_proxies = [p for p in results if p is not None]

    print(f"\nWorking proxies: {len(working_proxies)}/{len(proxies)}")
    
    # Save working proxies
    with open('working_proxies_ddg.txt', 'w') as f:
        for p in working_proxies:
            f.write(f"{p}\n")
    print("Saved to working_proxies_ddg.txt")

if __name__ == "__main__":
    asyncio.run(main())
