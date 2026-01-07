import json
import os
import sys
import logging
import time
from pathlib import Path
from urllib.parse import urlparse

# Add instagram_scraper to path
SCRAPER_DIR = Path("/home/nate/.gemini/antigravity/scratch/instagram_scraper")
if str(SCRAPER_DIR) not in sys.path:
    sys.path.append(str(SCRAPER_DIR))

# Mock config for LinkTreeResolver if needed, or just import it
# Since we are running in a different dir, we might need to handle imports carefully
try:
    from instagram_scraper_v2 import InstagramScraperV2
    from link_tree_resolver import LinkTreeResolver
except ImportError as e:
    print(f"Error importing from instagram_scraper: {e}")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

JSON_FILE = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/account_165_data.json")

# Credentials from main_scraper_v2.py
INSTAGRAM_USERNAME = "pnutnam5"
INSTAGRAM_PASSWORD = "vdw2ENR9gjh@bwu9nkd"

def get_root_domain(url):
    if not url: return None
    try:
        # Normalize protocol-less URLs or malformed ones
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url.lstrip(':')
            
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path.split('/')[0]
        
        # Clean domain
        domain = domain.lower().strip()
        if domain.startswith("www."):
            domain = domain[4:]
            
        # Remove common landing page/platform domains
        GENERIC_LANDING_PAGES = {
            'linktr.ee', 'linktree.com', 'bio.link', 'beacons.ai', 'lnk.bio', 
            'campsite.bio', 'msng.link', 'flow.page', 'shor.by', 'instagram.com', 
            'facebook.com', 'twitter.com', 'threads.net', 'threads.com',
            'toasttab.com', 'clover.com', 'ordering.app', 'ubereats.com',
            'doordash.com', 'grubhub.com', 'postmates.com', 'yelp.com',
            'untappd.com', 'streetfoodfinder.com', 'link.info', 'bio.fm',
            'tap.bio', 'linkpop.com', 'allmylinks.com', 'solo.to'
        }
        
        if domain in GENERIC_LANDING_PAGES:
            return None
            
        # For square.site, Shopify, etc., we might want the subdomain
        SUBDOMAIN_PLATFORMS = {'square.site', 'myshopify.com'}
        if any(domain.endswith('.' + p) for p in SUBDOMAIN_PLATFORMS):
            return domain
            
        # If it's still just Https or something invalid
        if len(domain) < 4 or '.' not in domain:
            return None
            
        return domain
    except:
        return None

def enrich():
    if not JSON_FILE.exists():
        logger.error(f"File {JSON_FILE} not found.")
        return

    with open(JSON_FILE, 'r') as f:
        data = json.load(f)

    # Identify targets: Has instagram, and (no website OR bad website)
    BAD_DOMAINS = {'toasttab.com', 'untappd.com', 'streetfoodfinder.com', 'Https:', 'https:'}
    targets = [
        r for r in data.get('details', []) 
        if r.get('instagram') and (
            not r.get('website') or 
            not r.get('website').strip() or 
            r.get('website') in BAD_DOMAINS or
            not '.' in r.get('website')
        ) and not r.get('linkedin')
    ]

    logger.info(f"Found {len(targets)} targets for Instagram enrichment.")

    if not targets:
        return

    # Initialize scraper
    scraper = InstagramScraperV2(username=INSTAGRAM_USERNAME, password=INSTAGRAM_PASSWORD)
    scraper.login()
    resolver = LinkTreeResolver()

    # Import proxy pool
    import proxy_pool

    updated_count = 0
    
    # For testing, we might want to limit
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if limit:
        targets = targets[:limit]
        logger.info(f"Testing on first {limit} targets.")

    for i, target in enumerate(targets):
        handle = target['instagram'].strip('@')
        
        # Set a random proxy for this target
        proxy = proxy_pool.get_random_proxy()
        if proxy:
            logger.info(f"Using proxy: {proxy}")
            # Inject proxy into Instaloader context
            scraper.loader.context._session.proxies = {
                'http': f'http://{proxy}',
                'https': f'http://{proxy}'
            }
        
        logger.info(f"[{i+1}/{len(targets)}] Scraping @{handle}...")
        
        try:
            profile = scraper.get_basic_profile(handle)
            if not profile:
                logger.warning(f"Failed to fetch profile for @{handle}")
                continue
            
            ext_url = profile.get('external_url')
            if not ext_url:
                logger.info(f"No external URL for @{handle}")
                continue
                
            # Resolve URL
            resolved_website = None
            if resolver.is_link_tree(ext_url):
                logger.info(f"Resolving link tree: {ext_url}")
                links = resolver.resolve_url(ext_url)
                # Pick the first non-social root domain
                for link in links.get('website_links', []):
                    domain = get_root_domain(link)
                    if domain:
                        resolved_website = domain
                        break
            else:
                resolved_website = get_root_domain(ext_url)

            if resolved_website:
                logger.info(f"Found website for @{handle}: {resolved_website}")
                target['website'] = resolved_website
                updated_count += 1
            else:
                logger.info(f"Could not find a valid business website for @{handle}")

            # Also try to get LinkedIn if possible from resolved links?
            # (Skipping for now to keep it simple, but we could if resolver returned them)

        except Exception as e:
            logger.error(f"Error processing @{handle}: {e}")
        
        # Sleep to be polite
        time.sleep(2)

    # Update summary stats
    data['with_website'] = sum(1 for r in data.get('details', []) if r.get('website') and r.get('website').strip())

    with open(JSON_FILE, 'w') as f:
        json.dump(data, f, indent=2)

    logger.info(f"Enrichment complete. Updated {updated_count} records.")

if __name__ == "__main__":
    enrich()
