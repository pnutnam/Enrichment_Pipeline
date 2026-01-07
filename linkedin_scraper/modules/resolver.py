import logging
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from typing import Optional

logger = logging.getLogger(__name__)

# Generic platform domains to resolve
GENERIC_DOMAINS = {
    'linktr.ee', 'linktree.com', 'bio.link', 'beacons.ai', 'lnk.bio', 
    'campsite.bio', 'msng.link', 'flow.page', 'shor.by', 'instagram.com', 
    'facebook.com', 'twitter.com', 'threads.net', 'threads.com',
    'toasttab.com', 'clover.com', 'ordering.app', 'ubereats.com',
    'doordash.com', 'grubhub.com', 'postmates.com', 'yelp.com',
    'untappd.com', 'streetfoodfinder.com', 'link.info', 'bio.fm',
    'tap.bio', 'linkpop.com', 'allmylinks.com', 'solo.to', 'myshopify.com', 
    'square.site', 'wordpress.com', 'wixsite.com', 'squarespace.com',
    'go.link', 'tinyurl.com', 'bit.ly', 't.co', 'goo.gl'
}

SOCIAL_DOMAINS = {
    "facebook.com", "instagram.com", "twitter.com", "x.com", "linkedin.com",
    "youtube.com", "tiktok.com", "pinterest.com", "threads.net",
    "play.google.com", "apps.apple.com", "music.apple.com", "spotify.com"
}

class DomainResolver:
    """Utility to resolve generic platforms to business root domains."""
    GENERIC_DOMAINS = GENERIC_DOMAINS
    SOCIAL_DOMAINS = SOCIAL_DOMAINS
    
    def __init__(self, user_agent: Optional[str] = None):
        self.headers = {
            'User-Agent': user_agent or 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }

    def normalize_domain(self, url: str) -> str:
        if not url: return ""
        url = str(url).lower()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain.strip()
        except:
            return ""

    def resolve(self, url: str) -> str:
        """Crawl generic page to find actual business website."""
        if not url: return ""
        
        domain = self.normalize_domain(url)
        if domain not in GENERIC_DOMAINS:
            return url

        logger.info(f"   -> Resolving generic platform: {domain}")
        try:
            if not url.startswith('http'): url = 'https://' + url
            response = requests.get(url, headers=self.headers, timeout=10, allow_redirects=True)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Strategy 1: Find any non-generic, non-social link
            for a in soup.find_all('a', href=True):
                href = a['href']
                if not href.startswith(('http://', 'https://')): continue
                
                parsed = urlparse(href)
                href_domain = parsed.netloc.lower().replace('www.', '')
                
                if not href_domain: continue
                if href_domain == domain: continue
                if any(sd in href_domain for sd in SOCIAL_DOMAINS): continue
                if any(gd in href_domain for gd in GENERIC_DOMAINS): continue
                
                # Success
                root_site = f"{parsed.scheme}://{parsed.netloc}"
                logger.info(f"   -> Resolved to {root_site}")
                return root_site
                
        except Exception as e:
            logger.warning(f"   -> Resolution failed for {url}: {e}")
            
        return url
