import os
import json
import logging
import time
import re
from pathlib import Path
import sys
SCRAPER_PATH = "/home/nate/.gemini/antigravity/scratch/linkedin_scraper"
if SCRAPER_PATH not in sys.path:
    sys.path.append(SCRAPER_PATH)

from ddg_search import ddg_search
from modules.credentials import get_search_pool
from env_shim import setup_env
import requests

# Initialize environment
setup_env()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

CONTACTS_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")

def google_search_snippets(query, limit=1):
    """Search Google Custom Search API and return snippets/titles."""
    pool = get_search_pool()
    for creds in pool:
        api_key, cx = creds["key"], creds["cx"]
        try:
            url = "https://www.googleapis.com/customsearch/v1"
            params = {"key": api_key, "cx": cx, "q": query, "num": limit}
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code == 200:
                items = resp.json().get("items", [])
                return [{"url": i.get("link"), "snippet": i.get("snippet"), "title": i.get("title")} for i in items]
            elif resp.status_code in [403, 429]:
                continue
        except Exception as e:
            logger.error(f"Google Search error: {e}")
    return []

def parse_snippet(name, snippet, search_title=""):
    """
    Parse a search snippet or title to find role, location, and description.
    """
    if not snippet and not search_title:
        return None, None, None

    # Skip generic LinkedIn marketing text
    if snippet and "professional community of 1 billion members" in snippet and not search_title:
        return None, None, snippet

    # Priority 1: Extract from Title (often the most accurate for roles)
    # E.g. "Nicole Van Vuuren - Director and Cosmetic Nurse - Brisbane | LinkedIn"
    title_res = None
    if search_title:
        search_title_clean = re.sub(r'\s*\| LinkedIn.*$', '', search_title, flags=re.IGNORECASE).strip()
        t_parts = re.split(r'\s+[-|·]\s+', search_title_clean)
        if len(t_parts) > 1:
            if name.lower() in t_parts[0].lower():
                title_res = t_parts[1].strip()
            else:
                # If name not in first part, maybe it's "Title - Name - Company" or similar
                for p in t_parts:
                    if name.lower() not in p.lower() and len(p.split()) < 10:
                        title_res = p.strip()
                        break

    # Cleaning snippet
    clean_snippet = snippet or ""
    name_parts = name.split()
    if name_parts and name_parts[0].lower() in clean_snippet.lower()[:40]:
        clean_snippet = re.sub(f"^{re.escape(name)}\\s*[-|·:;,]*\\s*", "", clean_snippet, flags=re.IGNORECASE).strip()

    # Split snippet
    s_parts = re.split(r'\s+[-|·]\s+', clean_snippet)
    
    snippet_title = s_parts[0].strip() if len(s_parts) > 0 else None
    location = s_parts[1].strip() if len(s_parts) > 1 else None
    
    # Keyword based boosting: If snippet_title contains strong role words, prefer it
    role_keywords = ["director", "nurse", "ceo", "owner", "manager", "president", "founder", "lead", "specialist"]
    final_title = title_res or snippet_title
    
    if snippet_title and any(k in snippet_title.lower() for k in role_keywords):
        final_title = snippet_title

    # Validation: If title looks like a location, swap
    loc_keywords = ["area", "greater", "united states", "utah", "metropolitan", "brisbane", "city"]
    if final_title and any(loc_word in final_title.lower() for loc_word in loc_keywords):
        if not location:
            location = final_title
            final_title = None

    return final_title, location, clean_snippet

def enrich_employees():
    json_files = list(CONTACTS_DIR.glob("*_linkedin_data.json"))
    logger.info(f"Found {len(json_files)} JSON files for enrichment.")

    stats = {"enriched": 0, "failed": 0, "total": 0}

    for json_file in json_files:
        logger.info(f"Processing {json_file.name}...")
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            employees = data.get('employees', [])
            updated = False
            
            for emp in employees:
                name = emp.get('name')
                if name != "Nicole Van Vuuren": continue
                
                stats["total"] += 1
                url = emp.get('url')
                
                # Check if already enriched (avoid duplicate work if needed, though here we want a fresh run)
                # If you want to skip, uncomment below:
                # if emp.get('title') and emp.get('location'): continue

                logger.info(f"  Enriching {name}...")
                
                # Use Google Search API for rich data first
                # Try 1: Exact Name + "linkedin" (High yield for rich snippets)
                query = f"\"{name}\" linkedin"
                results = google_search_snippets(query, limit=1)
                
                # Try 2: Name + URL (more specific if fallback needed)
                if not results:
                    query = f"{name} {url}"
                    results = google_search_snippets(query, limit=1)

                # Try 3: DDG fallback if Google failed/quotalimit
                if not results:
                    logger.info("    -> Falling back to DDG Search...")
                    query = f"\"{name}\" {url}"
                    results = ddg_search(query, limit=1)
                    if not results:
                        query = f"{name} {url}"
                        results = ddg_search(query, limit=1)

                if results:
                    snippet = results[0].get('snippet', '')
                    search_title = results[0].get('title', '')
                    logger.debug(f"    -> Results found. Title: {search_title}")
                    
                    title, location, description = parse_snippet(name, snippet, search_title)
                    
                    emp['title'] = title or emp.get('headline') or "N/A"
                    emp['location'] = location or "N/A"
                    emp['description'] = description or snippet
                    
                    logger.info(f"    -> Title: {emp['title']} | Location: {emp['location']}")
                    stats["enriched"] += 1
                    updated = True
                else:
                    logger.warning(f"    -> No results found for {name}")
                    stats["failed"] += 1
                
                # Rate limiting to be polite and avoid blocks
                time.sleep(2)

            if updated:
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)
                logger.info(f"  Saved updates to {json_file.name}")

        except Exception as e:
            logger.error(f"Error processing {json_file}: {e}")

    logger.info("\nEnrichment Summary:")
    logger.info(f"Total Employees: {stats['total']}")
    logger.info(f"Successfully Enriched: {stats['enriched']}")
    logger.info(f"Failed: {stats['failed']}")

if __name__ == "__main__":
    enrich_employees()
