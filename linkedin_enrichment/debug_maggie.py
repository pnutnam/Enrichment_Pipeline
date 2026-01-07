import sys
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add GSearch_client and linkedin_scraper to path
GSEARCH_CLIENT_PATH = Path('/home/nate/.gemini/antigravity/scratch/GSearch_client')
if str(GSEARCH_CLIENT_PATH) not in sys.path:
    sys.path.append(str(GSEARCH_CLIENT_PATH))

SCRAPER_PATH = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper')
if str(SCRAPER_PATH) not in sys.path:
    sys.path.append(str(SCRAPER_PATH))

from src.scraper import google_search

name = "Maggie Maenner"
url = "https://www.linkedin.com/in/maggie-maenner-718494338"
company = "Rank Fuse Digital Marketing"

queries = [
    f"{name} {url}",
    f"{name} {company} LinkedIn",
    f"{name} LinkedIn"
]

for query in queries:
    print(f"\n--- Testing Query: {query} ---")
    results = google_search(query, num_results=5)
    if not results:
        print("No results found.")
        continue
    
    for i, res in enumerate(results):
        print(f"[{i+1}] Title: {res.get('title')}")
        print(f"    Link: {res.get('link')}")
        print(f"    Snippet: {res.get('snippet')}")
        
        # Check normalization match
        u1 = url.lower().replace("http://", "").replace("https://", "").replace("www.", "").rstrip("/")
        u2 = res.get('link', '').lower().replace("http://", "").replace("https://", "").replace("www.", "").rstrip("/")
        if u1 == u2:
            print("    *** MATCH FOUND ***")
