
import asyncio
import aiohttp
from bs4 import BeautifulSoup
import random

PROXY_FILE = 'working_proxies_ddg.txt'

async def main():
    with open(PROXY_FILE, 'r') as f:
        proxies = [line.strip() for line in f if line.strip()]

    proxy = random.choice(proxies)
    proxy_url = f"http://{proxy}"
    print(f"Testing html.duckduckgo.com with proxy: {proxy}")
    
    url = "https://html.duckduckgo.com/html/"
    data = {'q': 'Roberto Alanís https://mx.linkedin.com/in/betoalanis'}
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Referer': 'https://html.duckduckgo.com/'
    } # HTML DDG requires Referer sometimes or POST

    async with aiohttp.ClientSession() as session:
        # DBG HTML uses POST usually or GET parameters
        # Try POST to /html/
        async with session.post(url, data=data, proxy=proxy_url, headers=headers) as resp:
            content = await resp.text()
            print(f"Status: {resp.status}")
            
            soup = BeautifulSoup(content, 'html.parser')
            results = soup.select('.result')
            print(f"Found {len(results)} results")
            
            if results:
                first = results[0]
                title = first.select_one('.result__a').get_text(strip=True)
                link = first.select_one('.result__a')['href']
                snippet = first.select_one('.result__snippet').get_text(strip=True)
                print(f"Title: {title}")
                print(f"Link: {link}")
                print(f"Snippet: {snippet}")

if __name__ == "__main__":
    asyncio.run(main())
