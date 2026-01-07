import requests
import json
import os
import sys

# Mock setup_env logic to get keys
SCRAPER_PATH = "/home/nate/.gemini/antigravity/scratch/linkedin_scraper"
if SCRAPER_PATH not in sys.path:
    sys.path.append(SCRAPER_PATH)

from modules.credentials import get_search_pool

def google_search(query):
    pool = get_search_pool()
    for creds in pool:
        api_key = creds["key"]
        cx = creds["cx"]
        url = "https://www.googleapis.com/customsearch/v1"
        params = {"key": api_key, "cx": cx, "q": query}
        resp = requests.get(url, params=params)
        if resp.status_code == 200:
            return resp.json().get("items", [])
    return []

query = "site:linkedin.com/in \"Nicole Van Vuuren\" \"The Haus of Aesthetics\""
items = google_search(query)
print(json.dumps(items, indent=2))
