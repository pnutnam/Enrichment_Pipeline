import sys
import os
import re
import time
import logging
from pathlib import Path
from urllib.parse import urlparse
from bs4 import BeautifulSoup

# Add necessary paths
BASE_DIR = Path('/home/nate/.gemini/antigravity/scratch')
sys.path.append(str(BASE_DIR / 'linkedin_scraper'))
sys.path.append(str(BASE_DIR / 'linkedin_enrichment'))

from modules.driver_utils import get_driver
from proxy_pool import get_random_proxy

logger = logging.getLogger(__name__)

PLATFORM_DOMAINS = [
    'linktr.ee', 'square.site', 'glossgenius.com', 'symplast.com', 
    'visitstore.bio', 'myshlf.us', 'stan.store', 'beacons.ai', 'campsite.bio',
    'appointmentrequestsapp.symplast.com'
]

COMMON_DOMAINS = [
    'gmail.com', 'yahoo.com', 'outlook.com', 'hotmail.com', 'icloud.com', 
    'me.com', 'msn.com', 'aol.com', 'sprinklr.com', 'squarespace.com', 
    'linktr.ee', 'facebook.com', 'instagram.com', 'twitter.com', 'youtube.com',
    'glossgenius.com', 'symplast.com', 'visitstore.bio', 'square.site',
    'google.com', 'apple.com', 'spotify.com'
]

def get_root(url):
    """Extract clean root domain."""
    if not url: return ""
    try:
        netloc = urlparse(url).netloc
        if not netloc and '://' not in url:
            netloc = urlparse("https://" + url).netloc
        domain = netloc.replace('www.', '').lower().strip()
        # Handle cases where path contains the domain (unlikely but safe)
        return domain.split('/')[0]
    except:
        return ""

def resolve_actual_website(platform_url):
    """Refined resolution: Email domain > Website/Contact buttons > Link consistency."""
    if not platform_url: return None
    
    logger.info(f"Resolving: {platform_url}")
    driver = None
    try:
        driver = get_driver(proxy=get_random_proxy())
        driver.get(platform_url)
        time.sleep(4)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        text = soup.get_text()
        
        # 1. Email Address (Custom Domain)
        emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
        for email in emails:
            dom = email.split('@')[-1].lower().strip()
            if dom not in COMMON_DOMAINS:
                logger.info(f"  Found email domain: {dom}")
                return dom
        
        # 2. Look for "Website" or "Contact" buttons
        for a in soup.find_all('a', href=True):
            btn_text = a.get_text(strip=True).lower()
            href = a['href']
            if any(key in btn_text for key in ['website', 'contact', 'book', 'official']):
                root = get_root(href)
                if root and root not in COMMON_DOMAINS and not any(p in root for p in PLATFORM_DOMAINS):
                    logger.info(f"  Found button match: {btn_text} -> {root}")
                    return root

        # 3. Fallback: Most Frequent External Root
        links = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            if href.startswith('http'):
                root = get_root(href)
                if root and root not in COMMON_DOMAINS and not any(p in root for p in PLATFORM_DOMAINS):
                    links.append(root)
        
        if links:
            best_root = max(set(links), key=links.count)
            logger.info(f"  Frequency match: {best_root}")
            return best_root
            
        return None
    except Exception as e:
        logger.error(f"  Resolution error: {e}")
        return None
    finally:
        if driver: driver.quit()

def is_platform_url(url):
    if not url: return False
    root = get_root(url)
    return any(p in root for p in PLATFORM_DOMAINS)
