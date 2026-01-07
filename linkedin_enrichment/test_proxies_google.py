import sys
import json
import logging
import os
import requests
from pathlib import Path

# Add paths
SCRAPER_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper')
ENRICHMENT_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_enrichment')
sys.path.append(str(SCRAPER_DIR))
sys.path.append(str(ENRICHMENT_DIR))

from proxy_pool import get_proxy_dict, get_random_proxy
from ddg_search import ddg_search
from modules.search import search_linkedin_urls
from batch_client import LinkedInBatchClient

# Config
ENUM_JSON = ENRICHMENT_DIR / "account_165_data.json"

def test_proxies_google():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)

    logger.info("--- Step 1: Direct Proxy Test (Google) ---")
    proxy_dict = get_proxy_dict()
    if not proxy_dict:
        logger.error("No proxies found in pool!")
    else:
        try:
            logger.info(f"Testing direct Google access with proxy: {proxy_dict['http']}")
            resp = requests.get("https://www.google.com", proxies=proxy_dict, timeout=10)
            logger.info(f"Response Code: {resp.status_code}")
            if resp.status_code == 200:
                logger.info("[SUCCESS] Proxy can reach Google.")
            else:
                logger.warning(f"[FAILURE] Google returned status {resp.status_code}")
        except Exception as e:
            logger.error(f"[ERROR] Proxy test failed: {e}")

    logger.info("\n--- Step 2: Testing Full Client Discovery for First 3 Targets ---")
    if not ENUM_JSON.exists():
        logger.error(f"Input file not found: {ENUM_JSON}")
        return

    client = LinkedInBatchClient(account_id=165, output_dir="/tmp/test_165")

    with open(ENUM_JSON, 'r') as f:
        data = json.load(f)

    details = data.get('details', [])
    targets = []
    for d in details:
        if d.get('website') or (d.get('name') and d.get('name') != "N/A"):
            targets.append(d)
        if len(targets) >= 3:
            break

    for target in targets:
        name = target.get('name')
        website = target.get('website')
        
        # Normalize domain for logging
        domain = ""
        if website:
            domain = website.lower().replace("https://", "").replace("http://", "").split("/")[0]
            if domain.startswith("www."): domain = domain[4:]
        
        logger.info(f"\nTarget: {name} (Domain: {domain})")
        
        try:
            linkedin_url = client._discover(domain, name)
            logger.info(f"Result URL: {linkedin_url if linkedin_url else 'No result'}")
        except Exception as e:
            logger.error(f"Discovery Error: {e}")

if __name__ == "__main__":
    test_proxies_google()
