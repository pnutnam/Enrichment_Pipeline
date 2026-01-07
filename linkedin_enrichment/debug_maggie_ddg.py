import sys
from pathlib import Path
import logging

# Add paths
SCRAPER_PATH = "/home/nate/.gemini/antigravity/scratch/linkedin_scraper"
ENRICHMENT_PATH = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment"
if ENRICHMENT_PATH not in sys.path:
    sys.path.append(ENRICHMENT_PATH)
if SCRAPER_PATH not in sys.path:
    sys.path.append(SCRAPER_PATH)

from ddg_search import ddg_search

name = "Maggie Maenner"
url = "https://www.linkedin.com/in/maggie-maenner-718494338"
domain = "rankfuse.com"

query = f"{name} {domain} LinkedIn"
print(f"Testing DDG Query: {query}")

results = ddg_search(query, limit=5)

if not results:
    print("No DDG results found.")
    sys.exit(0)

for i, res in enumerate(results):
    print(f"[{i+1}] Title: {res.get('title')}")
    print(f"    Link: {res.get('url')}")
    print(f"    Snippet: {res.get('snippet')}")
    
    # Check match
    u1 = url.lower().replace("http://", "").replace("https://", "").replace("www.", "").rstrip("/")
    u2 = res.get('url', '').lower().replace("http://", "").replace("https://", "").replace("www.", "").rstrip("/")
    if u1 == u2:
        print("    *** DDG MATCH FOUND ***")
