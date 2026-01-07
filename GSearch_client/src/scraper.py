import requests
import logging
import itertools
import random
import time
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from fake_useragent import UserAgent
from . import config

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

ua = UserAgent()

# Cycle through API Credential Pairs
api_cred_cycle = itertools.cycle(config.GOOGLE_SEARCH_CREDENTIALS)

def get_next_creds():
    return next(api_cred_cycle)

def get_random_headers():
    """Generates headers with a random User-Agent."""
    try:
        user_agent = ua.random
    except Exception:
        user_agent = config.BACKUP_USER_AGENT
        
    return {
        'User-Agent': user_agent,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }

def random_sleep(min_seconds=config.MIN_DELAY, max_seconds=config.MAX_DELAY):
    """Sleeps for a random amount of time to avoid detection."""
    sleep_time = random.uniform(min_seconds, max_seconds)
    logger.debug(f"Sleeping for {sleep_time:.2f} seconds...")
    time.sleep(sleep_time)

def google_search(query, num_results=10):
    """
    Performs a Google Custom Search using rotating keys.
    """
    results = []
    
    # Try multiple credentials if we get quota errors
    attempts = len(config.GOOGLE_SEARCH_CREDENTIALS)
    
    for _ in range(attempts):
        creds = get_next_creds()
        api_key = creds['key']
        cx = creds['cx']
        
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            'key': api_key,
            'cx': cx,
            'q': query,
            'num': num_results
        }
        
        try:
            random_sleep() # Throttle slightly to be safe (even though it's API)
            logger.info(f"Searching for '{query}' using key ...{api_key[-5:]}")
            
            # Use requests directly because the JSON API doesn't need User-Agent spoofing in the same way,
            # but we can add headers just in case if we were scraping. For API, standard requests are fine.
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                items = data.get('items', [])
                for item in items:
                    results.append({
                        'title': item.get('title'),
                        'link': item.get('link'),
                        'snippet': item.get('snippet'),
                        'pagemap': item.get('pagemap', {})
                    })
                return results
            elif response.status_code in [403, 429]:
                logger.warning(f"Quota exceeded (Status {response.status_code}) for key ...{api_key[-5:]}. Rotating to next key...")
                continue # Try next credential pair
            else:
                logger.error(f"Google API Error: {response.status_code} - {response.text}")
                continue
        except Exception as e:
            logger.error(f"Google Search Exception: {e}")
            continue
            
    return results
