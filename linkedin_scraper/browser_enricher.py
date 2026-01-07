
import json
import os
import argparse
import random
import sys
import shutil
import urllib.parse
import logging
import asyncio
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import aiohttp
from bs4 import BeautifulSoup

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

QUEUE_FILE = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper/failed_enrichment_queue.json')

def load_json_data(filepath: str) -> Dict:
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json_data(data: Dict, filepath: str):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def extract_info_from_snippet(snippet: str) -> Dict[str, Optional[str]]:
    """
    Extracts Experience and Location from the search snippet.
    """
    info = {
        'experience': None,
        'location': None
    }
    
    if not snippet:
        return info

    # Regex to find Experience
    exp_match = re.search(r'Experience:\s*(.*?)(?:\s·|\.\.\.|$)', snippet)
    if exp_match:
        info['experience'] = exp_match.group(1).strip()

    # Regex to find Location
    loc_match = re.search(r'Location:\s*(.*?)(?:\s·|\.\.\.|$)', snippet)
    if loc_match:
        info['location'] = loc_match.group(1).strip()
        
    return info

def clean_title(full_title: str, name: str) -> str:
    """
    Extracts the job title from the search result title.
    """
    cleaned = full_title.replace(" | LinkedIn", "").replace(" - LinkedIn", "")
    
    # Heuristic: If " - " exists, title is often after the first hyphen
    if " - " in cleaned:
        parts = cleaned.split(" - ", 1)
        if len(parts) > 1:
             cleaned = parts[1].strip()
    
    # Fallback/Safety: If name is still at start, strip it
    if cleaned.lower().startswith(name.lower()):
        cleaned = cleaned[len(name):].strip()
        
    cleaned = re.sub(r'^\s*-\s*', '', cleaned)
    return cleaned

def normalize_url(url: str) -> str:
    if not url:
        return ""
    u = url.lower().strip()
    u = u.replace("http://", "").replace("https://", "")
    u = u.replace("www.", "")
    if u.endswith('/'):
        u = u[:-1]
    return u

async def search_ddg_html(session: aiohttp.ClientSession, query: str, proxy_url: Optional[str]) -> Optional[Dict[str, str]]:
    """
    Performs a search on html.duckduckgo.com using aiohttp.
    """
    url = "https://html.duckduckgo.com/html/"
    data = {'q': query}
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Referer': 'https://html.duckduckgo.com/'
    }

    try:
        async with session.post(url, data=data, proxy=proxy_url, headers=headers, timeout=15) as resp:
            if resp.status != 200:
                logger.warning(f"Search failed: Status {resp.status}")
                return None

            content = await resp.text()
            soup = BeautifulSoup(content, 'html.parser')
            results = soup.select('.result')
            
            if not results:
                logger.warning("No results found in HTML response.")
                return None
                
            # Process first result
            first = results[0]
            title_element = first.select_one('.result__a')
            snippet_element = first.select_one('.result__snippet')
            
            if not title_element:
                return None

            title_text = title_element.get_text(strip=True)
            link_href = title_element['href']
            snippet_text = snippet_element.get_text(strip=True) if snippet_element else ""
            
            # DDG redirects links via /l/?kh=... sometimes, but html version usually gives direct links or redirect links.
            # If it is a DDG redirect, we might need to parse the real URL, but usually 'href' in HTML version is the relative redirect or absolute.
            # Let's hope for the best or decode it.
            # Actually, DDG HTML often gives 'https://duckduckgo.com/l/?uddg=...' 
            # We need to extract the 'uddg' param if so.
            
            if "duckduckgo.com/l/" in link_href:
                parsed = urllib.parse.urlparse(link_href)
                params = urllib.parse.parse_qs(parsed.query)
                if 'uddg' in params:
                    link_href = params['uddg'][0]

            logger.info(f"DDG extraction: {title_text} -> {link_href}")
            
            return {
                'title': title_text,
                'snippet': snippet_text,
                'link': link_href
            }

    except Exception as e:
        logger.error(f"Error during search: {e}")
        return None

async def process_queue():
    if not QUEUE_FILE.exists():
        logger.info("No queue file found.")
        return

    try:
        with open(QUEUE_FILE, 'r', encoding='utf-8') as f:
            queue = json.load(f)
    except Exception as e:
        logger.error(f"Failed to load queue: {e}")
        return
        
    if not queue:
        logger.info("Queue is empty.")
        return

    logger.info(f"Processing {len(queue)} items from queue.")
    
    # Load proxies
    proxies = []
    proxy_file = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper/proxyscrape_premium_http_proxies.txt')
    proxy_protocol = "http"
    
    if not proxy_file.exists():
         proxy_file = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper/working_proxies.txt')
         proxy_protocol = "socks5" # Assumption if fallback

    if proxy_file.exists():
        with open(proxy_file, 'r') as f:
            proxies = [line.strip() for line in f if line.strip()]
        logger.info(f"Loaded {len(proxies)} proxies from {proxy_file.name}.")
    else:
        logger.warning("No proxy file found. Running without proxies.")

    processed_indices = []

    async with aiohttp.ClientSession() as session:
        for i, item in enumerate(queue):
            name = item.get('name')
            url = item.get('url')
            source_file = item.get('source_file')
            
            # Retry loop for this item
            result = None
            MAX_RETRIES = 3
            
            for attempt in range(MAX_RETRIES):
                proxy_url = None
                if proxies:
                    proxy_address = random.choice(proxies)
                    proxy_url = f"{proxy_protocol}://{proxy_address}"
                    logger.info(f"Enriching {name} (Attempt {attempt+1}/{MAX_RETRIES}) using proxy: {proxy_address}")
                else:
                    logger.info(f"Enriching {name} (Attempt {attempt+1}/{MAX_RETRIES}) - No proxies.")
                
                # Query: Name + URL to ensure exact match
                query = f"{name} {url}"
                result = await search_ddg_html(session, query, proxy_url)
                
                if result:
                    break 
                
                # Random sleep between retries
                await asyncio.sleep(2)

            if result:
                title_text = result['title']
                snippet_text = result['snippet']
                link = result.get('link', '')
                
                # Normalize link to compare
                if normalize_url(link) == normalize_url(url):
                    logger.info(f"Found match: {title_text}")
                    extracted_info = extract_info_from_snippet(snippet_text)
                    cleaned_title = clean_title(title_text, name)
                    
                    # Update Source File
                    target_file = None
                    if source_file and os.path.exists(source_file):
                        target_file = source_file
                    elif source_file:
                        local_path = Path.cwd() / Path(source_file).name
                        if local_path.exists():
                            target_file = str(local_path)
                    
                    if target_file:
                        try:
                            source_data = load_json_data(target_file)
                            employees = source_data.get('employees', [])
                            user_found_in_source = False
                            for person in employees:
                                if person.get('url') == url:
                                    person['title'] = cleaned_title
                                    person['experience'] = extracted_info['experience']
                                    person['location'] = extracted_info['location']
                                    person['description'] = snippet_text
                                    person['enrichment_source'] = 'ddg_html_fallback'
                                    user_found_in_source = True
                                    break
                            
                            if user_found_in_source:
                                save_json_data(source_data, target_file)
                                logger.info(f"Updated {name} in {target_file}")
                                processed_indices.append(i)
                            else:
                                logger.warning(f"Could not find {name} in source file {target_file} to update.")
                        except Exception as e:
                            logger.error(f"Failed to update source file {target_file}: {e}")
                    else:
                        logger.error(f"Source file not found (checked absolute and local)")
                else:
                    logger.warning(f"URL mismatch: Expected {url} vs Found {link}")
            else:
                logger.warning(f"No result found for {name} after {MAX_RETRIES} attempts")

            # Be nice to DDG
            await asyncio.sleep(random.uniform(2, 5))

    # Remove processed items from queue
    if processed_indices:
        new_queue = [item for i, item in enumerate(queue) if i not in processed_indices]
        with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
            json.dump(new_queue, f, indent=2, ensure_ascii=False)
        logger.info(f"Removed {len(processed_indices)} processed items from queue. Remaining: {len(new_queue)}")
    else:
        logger.info("No items were successfully processed/removed from queue.")

if __name__ == "__main__":
    asyncio.run(process_queue())
