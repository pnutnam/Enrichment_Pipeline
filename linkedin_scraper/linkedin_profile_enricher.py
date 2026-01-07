import json
import os
import sys
from pathlib import Path
import re
import logging
from typing import List, Dict, Optional

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Add GSearch_client to path to reuse its modules
GSEARCH_CLIENT_PATH = Path('/home/nate/.gemini/antigravity/scratch/GSearch_client')
if str(GSEARCH_CLIENT_PATH) not in sys.path:
    sys.path.append(str(GSEARCH_CLIENT_PATH))

try:
    from src.scraper import google_search
    from src import config
except ImportError as e:
    logger.error(f"Failed to import from GSearch_client at {GSEARCH_CLIENT_PATH}. Error: {e}")
    sys.exit(1)

# Add linkedin_enrichment to path for ddg_search
ENRICHMENT_PATH = Path('/home/nate/.gemini/antigravity/scratch/linkedin_enrichment')
if str(ENRICHMENT_PATH) not in sys.path:
    sys.path.append(str(ENRICHMENT_PATH))

try:
    from ddg_search import ddg_search
except ImportError as e:
    logger.error(f"Failed to import ddg_search from {ENRICHMENT_PATH}. Error: {e}")
    # We can continue with just Google if needed, but the user wants browser first.
    def ddg_search(q, limit=0): return []

def load_json_data(filepath: str) -> Dict:
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json_data(data: Dict, filepath: str):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def extract_info_from_snippet(snippet: str) -> Dict[str, Optional[str]]:
    """
    Extracts Experience and Location from the Google Search snippet.
    Example snippet: "Experience: Queen Transportation · Location: Greater Houston ..."
    """
    info = {
        'experience': None,
        'location': None
    }
    
    if not snippet:
        return info

    # Regex to find Experience
    # Looks for "Experience:" followed by text until "·" or end of string, loosely
    exp_match = re.search(r'Experience:\s*(.*?)(?:\s·|\.\.\.|$)', snippet)
    if exp_match:
        info['experience'] = exp_match.group(1).replace("\u00b7", " ").strip()

    # Regex to find Location
    # Looks for "Location:" followed by text until "·" or end of string
    loc_match = re.search(r'Location:\s*(.*?)(?:\s·|\.\.\.|$)', snippet)
    if loc_match:
        info['location'] = loc_match.group(1).replace("\u00b7", " ").strip()
        
    return info

def clean_title(full_title: str, name: str) -> str:
    """
    Extracts the job title from the Google Search result title.
    Typical format: "{Name} - {Title} - {Company} | LinkedIn" or "{Name} - {Title} | LinkedIn"
    """
    # Remove " | LinkedIn" suffix
    cleaned = full_title.replace(" | LinkedIn", "").replace(" - LinkedIn", "")
    
    # Remove Name prefix
    # Case insensitive replacement of the name at the start
    if cleaned.lower().startswith(name.lower()):
        cleaned = cleaned[len(name):].strip()
        
    # Remove leading " - " or "- "
    cleaned = re.sub(r'^\s*-\s*', '', cleaned)
    
    return cleaned.replace("\u00b7", " ").strip()

def normalize_url(url: str) -> str:
    """
    Normalize LinkedIn URL for strict comparison:
    - Strip protocol (http/https)
    - Strip all subdomains (www, uk, in, etc.)
    - Strip trailing slash
    - Strip URL parameters
    """
    if not url:
        return ""
    u = url.lower().strip()
    u = u.replace("http://", "").replace("https://", "")
    # Remove any subdomain prefix before linkedin.com (e.g., uk.linkedin.com -> linkedin.com)
    u = re.sub(r'^.*?linkedin\.com', 'linkedin.com', u)
    if u.endswith('/'):
        u = u[:-1]
    # Remove URL parameters (e.g., ?session_redirect=...)
    u = u.split('?')[0]
    return u


def enrich_profiles(input_file: str):
    data = load_json_data(input_file)
    
    company_name = data.get('name', '')
    people = data.get('employees', [])
    if not people:
        logger.warning("No 'employees' found in the file.")
        return

    logger.info(f"Found {len(people)} profiles to enrich for company '{company_name}'.")
    
    failed_profiles = []

    for person in people:
        name = person.get('name')
        url = person.get('url')
        
        if not name or not url:
            continue
            
        if "null" in name.lower() or "null" in url.lower():
            logger.info(f"Skipping likely invalid profile: {name}")
            continue

        # Strategy: Try specific query first, then broader queries
        queries = []
        queries.append(f"{name} {url}") # Most specific
        if company_name:
            queries.append(f"{name} {company_name} LinkedIn") # Name + Company
        queries.append(f"{name} LinkedIn") # Just Name
        
        found = False
        
        norm_target = normalize_url(url)
        
        # 1. Try DDG first (User says it's more effective/efficient)
        for i, query in enumerate(queries):
            logger.info(f"DDG Attempt {i+1}: {query}")
            ddg_results = ddg_search(query, limit=5)
            if ddg_results:
                for res in ddg_results:
                    res_url = res.get('url', '')
                    if normalize_url(res_url) == norm_target:
                        person['title'] = clean_title(res.get('title', ''), name)
                        # Snippet enrichment
                        extracted = extract_info_from_snippet(res.get('snippet', ''))
                        person['experience'] = extracted['experience']
                        person['location'] = extracted['location']
                        person['description'] = res.get('snippet', '').replace("\u00b7", " ").strip()
                        person['enrichment_source'] = 'ddg_browser_agent'
                        
                        logger.info(f"MATCH FOUND (DDG): {name} ({res_url} == {url}). Title='{person['title']}'")
                        found = True
                        break
            if found: break

        # 2. Fallback to Google Search API if DDG failed
        if not found:
            for i, query in enumerate(queries):
                logger.info(f"Google API Attempt {i+1}: {query}")
                results = google_search(query, num_results=5)
                if results:
                    for result in results:
                        link = result.get('link', '')
                        if normalize_url(link) == norm_target:
                            person['title'] = clean_title(result.get('title', ''), name)
                            extracted = extract_info_from_snippet(result.get('snippet', ''))
                            person['experience'] = extracted['experience']
                            person['location'] = extracted['location']
                            person['description'] = result.get('snippet', '').replace("\u00b7", " ").strip()
                            person['enrichment_source'] = 'google_api'
                            
                            logger.info(f"MATCH FOUND (Google): {name} ({link} == {url}). Title='{person['title']}'")
                            found = True
                            break
                if found: break
        
        if not found:
            logger.info(f"Queueing {name} for browser enrichment (0 results from API).")
            failed_profiles.append({
                'name': name,
                'url': url,
                'company': company_name,
                'source_file': str(Path(input_file).resolve())
            })

    save_json_data(data, input_file)
    
    if failed_profiles:
        queue_file = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper/failed_enrichment_queue.json')
        queue_data = []
        if queue_file.exists():
             with open(queue_file, 'r', encoding='utf-8') as f:
                 try:
                     queue_data = json.load(f)
                 except json.JSONDecodeError:
                     pass
        
        queue_data.extend(failed_profiles)
        
        with open(queue_file, 'w', encoding='utf-8') as f:
            json.dump(queue_data, f, indent=2, ensure_ascii=False)
            
        logger.info(f"Queued {len(failed_profiles)} profiles to {queue_file}")

    logger.info(f"Done. Updated {input_file}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python linkedin_profile_enricher.py <json_file_path_or_directory>")
        sys.exit(1)
        
    path = Path(sys.argv[1])
    if path.is_dir():
        for json_file in path.glob("*_linkedin_data.json"):
            logger.info(f"\nProcessing file: {json_file.name}")
            enrich_profiles(str(json_file))
    else:
        enrich_profiles(str(path))
