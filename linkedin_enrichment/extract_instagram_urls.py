#!/usr/bin/env python3
"""
Extract website URLs from Instagram bios for customers without websites.
Navigates landing page providers (Linktree, Beacons, etc.) to find root domains.
"""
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

try:
    from instagram_scraper_v2 import InstagramScraperV2
    from link_tree_resolver import LinkTreeResolver
except ImportError as e:
    print(f"Error importing from instagram_scraper: {e}")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")

# Credentials
INSTAGRAM_USERNAME = "pnutnam2@gmail.com"
INSTAGRAM_PASSWORD = "EQU1yfz7cyn.gbn*ejk"

def get_root_domain(url):
    """Extract root domain from URL, excluding landing page providers"""
    if not url:
        return None
    try:
        # Normalize protocol-less URLs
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
            'tap.bio', 'linkpop.com', 'allmylinks.com', 'solo.to', 'x.com',
            'tiktok.com', 'youtube.com', 'pinterest.com', 'snapchat.com'
        }
        
        if domain in GENERIC_LANDING_PAGES:
            return None
            
        # For square.site, Shopify, etc., we want the subdomain
        SUBDOMAIN_PLATFORMS = {'square.site', 'myshopify.com', 'wixsite.com', 'webflow.io'}
        if any(domain.endswith('.' + p) for p in SUBDOMAIN_PLATFORMS):
            return domain
            
        # Validate domain
        if len(domain) < 4 or '.' not in domain:
            return None
            
        return domain
    except:
        return None

def process_account_file(account_file, scraper, resolver):
    """Process a single account JSON file"""
    account_id = account_file.stem.split('_')[1]
    logger.info(f"\n{'='*80}")
    logger.info(f"Processing Account {account_id}")
    logger.info(f"{'='*80}")
    
    with open(account_file, 'r') as f:
        data = json.load(f)
    
    details = data.get('details', [])
    
    # Find targets: Has Instagram, no website (or bad website)
    BAD_DOMAINS = {'toasttab.com', 'untappd.com', 'streetfoodfinder.com', 'Https:', 'https:'}
    targets = [
        customer for customer in details
        if customer.get('instagram') and (
            not customer.get('website') or 
            not customer.get('website').strip() or 
            customer.get('website') in BAD_DOMAINS or
            '.' not in customer.get('website', '')
        )
    ]
    
    logger.info(f"Found {len(targets)} customers with Instagram but no valid website")
    
    if not targets:
        return 0, []
    
    # Check for limit argument
    if len(sys.argv) > 1:
        try:
            limit = int(sys.argv[1])
            logger.info(f"Limiting to first {limit} targets for testing")
            targets = targets[:limit]
        except ValueError:
            pass
            
    # Import proxy pool
    sys.path.append(str(ENRICHMENT_DIR))
    import proxy_pool
    
    updated_count = 0
    found_urls = []
    
    for i, target in enumerate(targets, 1):
        handle = target['instagram'].strip('@')
        customer_id = target['id']
        
        # Set a random proxy for this target
        proxy = proxy_pool.get_random_proxy()
        if proxy:
            logger.info(f"[{i}/{len(targets)}] Processing @{handle} with proxy {proxy[:20]}...")
            # Inject proxy into Instaloader context
            scraper.loader.context._session.proxies = {
                'http': f'http://{proxy}',
                'https': f'http://{proxy}'
            }
        else:
            logger.info(f"[{i}/{len(targets)}] Processing @{handle} (no proxy)...")
        
        try:
            logger.info(f"  Invoking get_basic_profile for {handle}...")
            # Scrape Instagram profile using get_basic_profile
            profile_data = scraper.get_basic_profile(handle)
            logger.info(f"  get_basic_profile returned for {handle}")
            
            if not profile_data:
                logger.warning(f"  No profile data for @{handle}")
                continue
            
            # Extract bio URL
            bio_url = profile_data.get('external_url')
            
            if not bio_url:
                logger.info(f"  No bio URL found")
                continue
            
            # Resolve if it's a landing page or just a redirect
            resolved_url = None
            final_domain = None
            
            # Check if it's a Linktree/landing page
            if resolver.is_link_tree(bio_url):
                logger.info(f"  Detected landing page: {bio_url}")
                resolved_data = resolver.resolve_url(bio_url)
                
                # Pick the first valid website link that isn't blacklisted
                website_links = resolved_data.get('website_links', [])
                if website_links:
                    # Prefer non-generic links
                    for link in website_links:
                        domain = get_root_domain(link)
                        if domain:
                            resolved_url = link
                            logger.info(f"  Selected link from landing page: {resolved_url}")
                            break
            
            # If not resolved yet (not a linktree, or empty linktree), check for redirects
            if not resolved_url:
                # Use scraper's internal resolver if available, otherwise just use bio_url
                if hasattr(scraper, '_resolve_final_url'):
                    resolved_url = scraper._resolve_final_url(bio_url)
                else:
                    resolved_url = bio_url
            
            # Extract root domain
            final_url = resolved_url if resolved_url else bio_url
            root_domain = get_root_domain(final_url)
            
            if root_domain:
                # Update customer record
                target['website'] = f"https://{root_domain}"
                updated_count += 1
                
                found_urls.append({
                    'account_id': account_id,
                    'customer_id': customer_id,
                    'instagram': handle,
                    'bio_url': bio_url,
                    'resolved_url': resolved_url,
                    'final_domain': root_domain
                })
                
                logger.info(f"  ✓ Updated website to: {root_domain}")
            else:
                logger.info(f"  ✗ Could not extract valid domain from {final_url}")
            
            # Rate limiting
            time.sleep(2)
            
        except Exception as e:
            logger.error(f"  Error processing @{handle}: {e}")
            continue
    
    # Save updated file
    if updated_count > 0:
        with open(account_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Update summary stats
        data['with_website'] = sum(1 for c in details if c.get('website') and c['website'].strip())
        
        with open(account_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        logger.info(f"\n✓ Account {account_id}: Updated {updated_count} customers")
    
    return updated_count, found_urls

def main():
    # Find all account data files
    account_files = sorted(ENRICHMENT_DIR.glob("account_*_data.json"))
    
    if not account_files:
        logger.error("No account data files found!")
        return
    
    logger.info("="*80)
    logger.info("Instagram Bio URL Extraction")
    logger.info("="*80)
    logger.info(f"Found {len(account_files)} account files")
    
    # Initialize scraper and resolver
    logger.info("\nInitializing Instagram scraper with authentication...")
    scraper = InstagramScraperV2(username=INSTAGRAM_USERNAME, password=INSTAGRAM_PASSWORD)
    scraper.login()
    
    resolver = LinkTreeResolver()
    
    total_updated = 0
    all_found_urls = []
    
    for account_file in account_files:
        updated, found_urls = process_account_file(account_file, scraper, resolver)
        total_updated += updated
        all_found_urls.extend(found_urls)
    
    # Save summary
    summary_file = ENRICHMENT_DIR / "instagram_url_extraction_summary.json"
    with open(summary_file, 'w') as f:
        json.dump({
            'total_updated': total_updated,
            'urls_found': all_found_urls
        }, f, indent=2)
    
    logger.info(f"\n{'='*80}")
    logger.info(f"INSTAGRAM URL EXTRACTION COMPLETE")
    logger.info(f"{'='*80}")
    logger.info(f"Total customers updated: {total_updated}")
    logger.info(f"Summary saved to: {summary_file}")
    
    # Print summary by account
    logger.info(f"\nURLs found by account:")
    by_account = {}
    for url_data in all_found_urls:
        account_id = url_data['account_id']
        if account_id not in by_account:
            by_account[account_id] = []
        by_account[account_id].append(url_data)
    
    for account_id in sorted(by_account.keys()):
        urls = by_account[account_id]
        logger.info(f"  Account {account_id}: {len(urls)} URLs")
        for url_data in urls[:5]:  # Show first 5
            logger.info(f"    @{url_data['instagram']} → {url_data['final_domain']}")
        if len(urls) > 5:
            logger.info(f"    ... and {len(urls) - 5} more")

if __name__ == "__main__":
    main()
