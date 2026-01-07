import requests
from bs4 import BeautifulSoup
import urllib.parse
import logging
from proxy_pool import get_proxy_dict

logger = logging.getLogger(__name__)

def ddg_search(query_term: str, limit=5):
    """
    Search DuckDuckGo (HTML version) for LinkedIn profiles.
    """
    suffix = " linkedin" if "linkedin" not in query_term.lower() else ""
    query = f"{query_term}{suffix}"
    
    url = "https://html.duckduckgo.com/html/"
    data = {'q': query}
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Referer': 'https://html.duckduckgo.com/',
        'Origin': 'https://html.duckduckgo.com'
    }
    
    proxies = get_proxy_dict()
    
    results = [] # Initialize results list
    try:
        logger.info(f"DDG Search: {query} (using residential proxy)")
        resp = requests.post(url, data=data, proxies=proxies, headers=headers, timeout=15)
        
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, 'html.parser')
            items = soup.select('.result')
            
            for item in items:
                link_el = item.select_one('.result__a')
                snippet_el = item.select_one('.result__snippet')
                if link_el and link_el.has_attr('href'):
                    href = link_el['href']
                    if href.startswith('/l/?kh=-1&uddg='):
                        actual_url = urllib.parse.unquote(href.split('uddg=')[1].split('&')[0])
                        href = actual_url
                    
                    if any(x in href for x in ["linkedin.com/company", "linkedin.com/in/", "linkedin.com/posts"]):
                        results.append({
                            "url": href,
                            "snippet": snippet_el.get_text(strip=True) if snippet_el else "",
                            "title": link_el.get_text(strip=True)
                        })
                        if len(results) >= limit:
                            break
            
            if results:
                return results
            else:
                logger.warning("DDG Search returned no LinkedIn results.")
                return []
        else:
            logger.warning(f"DDG Search failed with status {resp.status_code}")
    except Exception as e:
        logger.error(f"DDG Search error: {e}")
            
    return results
