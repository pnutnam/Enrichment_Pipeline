import os
import sys
import logging
import requests

# Add to path
SCRAPER_PATH = "/home/nate/.gemini/antigravity/scratch/linkedin_scraper"
if SCRAPER_PATH not in sys.path:
    sys.path.append(SCRAPER_PATH)

from modules.credentials import get_search_pool
from env_shim import setup_env

setup_env()
pool = get_search_pool()

print(f"Testing {len(pool)} keys...")

for i, creds in enumerate(pool):
    key = creds["key"]
    cx = creds["cx"]
    url = "https://www.googleapis.com/customsearch/v1"
    params = {"key": key, "cx": cx, "q": "google", "num": 1}
    try:
        resp = requests.get(url, params=params, timeout=5)
        if resp.status_code == 200:
            print(f"Key {i+1} (...{key[-4:]}): WORKING (200 OK)")
        else:
            print(f"Key {i+1} (...{key[-4:]}): FAILED ({resp.status_code}) - {resp.json().get('error', {}).get('message', 'Unknown error')}")
    except Exception as e:
        print(f"Key {i+1} (...{key[-4:]}): ERROR - {e}")
