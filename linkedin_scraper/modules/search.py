import requests
import logging
import urllib.parse
from .credentials import get_search_pool

logger = logging.getLogger(__name__)

def search_linkedin_urls(query_term: str, limit=5, is_company=True) -> list:
    """
    Search for LinkedIn URLs using Google.
    If is_company is True, query is refined for company pages.
    """
    if is_company:
        query = f"site:linkedin.com/company {query_term}"
    else:
        query = f"site:linkedin.com/in {query_term}"
        
    pool = get_search_pool()
    all_results = []
    
    for creds in pool:
        api_key = creds["key"]
        cx = creds["cx"]
        try:
            url = "https://www.googleapis.com/customsearch/v1"
            params = {
                "key": api_key,
                "cx": cx,
                "q": query,
                "num": min(limit, 10)
            }
            
            logger.info(f"Searching: {query} (Key: ...{api_key[-4:]})")
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code == 200:
                items = resp.json().get("items", [])
                for item in items:
                    link = item.get("link", "")
                    if "linkedin.com/company/" in link or "linkedin.com/in/" in link:
                        if link not in all_results:
                            all_results.append(link)
                
                if all_results:
                    return all_results[:limit]
                else:
                    return [] 
            elif resp.status_code in [403, 429]:
                logger.warning(f"Quota Exceeded/Rate Limit (Key ending {api_key[-4:]}). Rotating...")
                continue 
            else:
                logger.warning(f"Search API Error {resp.status_code} for key {api_key[-4:]}: {resp.text}")
                continue 
                
        except Exception as e:
            logger.error(f"Search Exception for key {api_key[-4:]}: {e}")
            continue
            
    return all_results[:limit]

def search_linkedin_by_name(name: str, region: str = "Arizona", limit=3) -> list:
    """Proven pattern: search for brand name + region."""
    query = f"\"{name}\" {region}"
    return search_linkedin_urls(query, limit=limit, is_company=True)

def search_people(brand: str, limit=5) -> list:
    """Search for personal profiles at a specific brand."""
    query = f"\"at {brand}\""
    return search_linkedin_urls(query, limit=limit, is_company=False)
