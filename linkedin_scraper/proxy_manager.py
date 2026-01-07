import asyncio
import aiohttp
from aiohttp_socks import ProxyConnector
import logging
import random
import time
from typing import List, Optional

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

PROXY_SOURCES = [
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
    "https://raw.githubusercontent.com/hookzof/socks5_list/master/proxy.txt"
]

VALIDATION_TARGET = "http://m.facebook.com"
MAX_TIMEOUT = 5  # Seconds
MAX_CONCURRENT_CHECKS = 50

class ProxyManager:
    def __init__(self):
        self.proxies: List[str] = []
        self.working_proxies: List[str] = []
        self.lock = asyncio.Lock()

    async def fetch_proxies(self):
        """Fetches SOCKS5 proxies from public GitHub lists."""
        logger.info("Fetching proxies from sources...")
        async with aiohttp.ClientSession() as session:
            for url in PROXY_SOURCES:
                try:
                    async with session.get(url, timeout=10) as response:
                        if response.status == 200:
                            content = await response.text()
                            lines = content.strip().splitlines()
                            # Basic cleanup
                            found = [line.strip() for line in lines if ":" in line]
                            self.proxies.extend(found)
                            logger.info(f"Fetched {len(found)} proxies from {url}")
                except Exception as e:
                    logger.error(f"Failed to fetch from {url}: {e}")
        
        # Deduplicate
        self.proxies = list(set(self.proxies))
        logger.info(f"Total unique proxies fetched: {len(self.proxies)}")

    async def validate_proxy(self, proxy: str) -> Optional[str]:
        """Checks if a proxy is alive and can reach the target within timeout."""
        proxy_url = f"socks5://{proxy}"
        try:
            connector = ProxyConnector.from_url(proxy_url)
            start_time = time.time()
            async with aiohttp.ClientSession(connector=connector, timeout=aiohttp.ClientTimeout(total=MAX_TIMEOUT)) as session:
                async with session.get(VALIDATION_TARGET, allow_redirects=True) as response:
                    if response.status == 200:
                        elapsed = time.time() - start_time
                        logger.debug(f"Proxy {proxy} is valid (Latency: {elapsed:.2f}s)")
                        return proxy
        except Exception:
            pass
        return None

    async def validate_all(self):
        """Validates all fetched proxies concurrently."""
        logger.info(f"Starting validation for {len(self.proxies)} proxies...")
        self.working_proxies = []
        
        chunk_size = MAX_CONCURRENT_CHECKS
        for i in range(0, len(self.proxies), chunk_size):
            chunk = self.proxies[i:i + chunk_size]
            tasks = [self.validate_proxy(p) for p in chunk]
            results = await asyncio.gather(*tasks)
            
            valid_batch = [r for r in results if r]
            if valid_batch:
                self.working_proxies.extend(valid_batch)
                logger.info(f"Batch {i//chunk_size + 1}: Found {len(valid_batch)} valid proxies.")

        logger.info(f"Validation complete. Total working proxies: {len(self.working_proxies)}")
        
        # Save to file
        with open("working_proxies.txt", "w") as f:
            for p in self.working_proxies:
                f.write(p + "\n")

    def get_proxy(self):
        """Returns a random working proxy."""
        if not self.working_proxies:
            return None
        return random.choice(self.working_proxies)

if __name__ == "__main__":
    manager = ProxyManager()
    loop = asyncio.get_event_loop()
    loop.run_until_complete(manager.fetch_proxies())
    loop.run_until_complete(manager.validate_all())
