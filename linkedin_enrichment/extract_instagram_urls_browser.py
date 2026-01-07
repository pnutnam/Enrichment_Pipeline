#!/usr/bin/env python3
"""
Extract website URLs from Instagram bios using Selenium (browser-based scraping).
Bypasses Instagram API restrictions by scraping the actual web pages.
"""
import json
import os
import sys
import logging
import time
from pathlib import Path
from urllib.parse import urlparse, parse_qs

# Add instagram_scraper to path
SCRAPER_DIR = Path("/home/nate/.gemini/antigravity/scratch/instagram_scraper")
ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")

if str(SCRAPER_DIR) not in sys.path:
    sys.path.append(str(SCRAPER_DIR))
if str(ENRICHMENT_DIR) not in sys.path:
    sys.path.append(str(ENRICHMENT_DIR))

try:
    from link_tree_resolver import LinkTreeResolver
    from driver_utils import get_driver
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from bs4 import BeautifulSoup
except ImportError as e:
    print(f"Error importing dependencies: {e}")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Credentials for login
INSTAGRAM_USERNAME = "pnutnam2@gmail.com"
INSTAGRAM_PASSWORD = "EQU1yfz7cyn.gbn*ejk"

def get_root_domain(url):
    """Extract root domain from URL, excluding landing page providers"""
    if not url:
        return None
    try:
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url.lstrip(':')
            
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path.split('/')[0]
        domain = domain.lower().strip()
        
        if domain.startswith("www."):
            domain = domain[4:]
            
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
            
        SUBDOMAIN_PLATFORMS = {'square.site', 'myshopify.com', 'wixsite.com', 'webflow.io'}
        if any(domain.endswith('.' + p) for p in SUBDOMAIN_PLATFORMS):
            return domain
            
        if len(domain) < 4 or '.' not in domain:
            return None
            
        return domain
    except:
        return None

def instagram_login(driver, username, password):
    """Login to Instagram"""
    try:
        logger.info("Logging in to Instagram...")
        driver.get("https://www.instagram.com/accounts/login/")
        time.sleep(5)
        
        # Enter username
        username_input = driver.find_element(By.NAME, "username")
        username_input.send_keys(username)
        time.sleep(1)
        
        # Enter password
        password_input = driver.find_element(By.NAME, "password")
        password_input.send_keys(password)
        time.sleep(1)
        
        # Click login
        password_input.send_keys(Keys.RETURN)
        time.sleep(10)
        
        # Handle "Save Info" popup
        try:
            not_now_btn = driver.find_element(By.XPATH, "//div[text()='Not now']")
            not_now_btn.click()
            time.sleep(2)
            logger.info("Dismissed 'Save Info' popup")
        except:
            logger.info("No 'Save Info' popup found")
        
        # Handle "Turn on Notifications" popup
        try:
            notif_btn = driver.find_element(By.XPATH, "//button[text()='Not Now']")
            notif_btn.click()
            time.sleep(2)
            logger.info("Dismissed 'Notifications' popup")
        except:
            logger.info("No 'Notifications' popup found")
        
        logger.info("Login completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Login failed: {e}")
        return False

def scrape_bio_url_selenium(username, driver):
    """Scrape Instagram bio URL using Selenium (requires logged-in session)"""
    try:
        url = f"https://www.instagram.com/{username}/"
        driver.get(url)
        time.sleep(5)
        
        # Check if page exists
        if "Page Not Found" in driver.title:
            logger.warning(f"Profile {username} not found")
            return None
        
        # Wait for content to load
        time.sleep(3)
        
        # Find bio link using the correct selector
        try:
            # Look for Instagram's link shim (l.instagram.com)
            bio_link_element = driver.find_element(By.CSS_SELECTOR, 'a[href*="l.instagram.com"]')
            href = bio_link_element.get_attribute('href')
            
            # Extract the actual URL from the redirect parameter
            parsed = urlparse(href)
            query = parse_qs(parsed.query)
            if 'u' in query:
                actual_url = query['u'][0]
                return actual_url
            else:
                return href
                
        except:
            # Fallback: look for any external link
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            links = soup.find_all('a', href=True)
            
            for link in links:
                href = link['href']
                # Skip Instagram internal links
                if any(pattern in href for pattern in ['/accounts/', '/explore/', '/legal/', 'about.instagram.com', 'help.instagram.com']):
                    continue
                # Look for external links
                if href.startswith('http') and 'instagram.com' not in href:
                    return href
            
            return None
        
    except Exception as e:
        logger.error(f"Error scraping {username}: {e}")
        return None

def process_account_file(account_file, driver, resolver):
    """Process a single account JSON file"""
    account_id = account_file.stem.split('_')[1]
    logger.info(f"\n{'='*80}")
    logger.info(f"Processing Account {account_id}")
    logger.info(f"{'='*80}")
    
    with open(account_file, 'r') as f:
        data = json.load(f)
    
    details = data.get('details', [])
    
    # Find targets: Has Instagram, no website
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
    
    updated_count = 0
    found_urls = []
    
    for i, target in enumerate(targets, 1):
        handle = target['instagram'].strip('@')
        customer_id = target['id']
        
        logger.info(f"[{i}/{len(targets)}] Processing @{handle} (ID: {customer_id})...")
        
        try:
            # Scrape bio URL
            bio_url = scrape_bio_url_selenium(handle, driver)
            
            if not bio_url:
                logger.info(f"  No bio URL found")
                continue
            
            logger.info(f"  Found bio URL: {bio_url}")
            
            # Resolve if it's a landing page
            resolved_url = None
            
            if resolver.is_link_tree(bio_url):
                logger.info(f"  Detected landing page: {bio_url}")
                resolved_data = resolver.resolve_url(bio_url)
                
                website_links = resolved_data.get('website_links', [])
                if website_links:
                    for link in website_links:
                        domain = get_root_domain(link)
                        if domain:
                            resolved_url = link
                            logger.info(f"  Selected link from landing page: {resolved_url}")
                            break
            
            if not resolved_url:
                resolved_url = bio_url
            
            # Extract root domain
            root_domain = get_root_domain(resolved_url)
            
            if root_domain:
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
                logger.info(f"  ✗ Could not extract valid domain from {resolved_url}")
            
            # Rate limiting
            time.sleep(3)
            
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
    account_files = sorted(ENRICHMENT_DIR.glob("account_*_data.json"))
    
    if not account_files:
        logger.error("No account data files found!")
        return
    
    logger.info("="*80)
    logger.info("Instagram Bio URL Extraction (Browser-Based)")
    logger.info("="*80)
    logger.info(f"Found {len(account_files)} account files")
    
    # Initialize driver and resolver
    logger.info("\nInitializing browser...")
    driver = get_driver()
    
    # Login to Instagram
    if not instagram_login(driver, INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD):
        logger.error("Failed to login to Instagram. Exiting.")
        driver.quit()
        return
    
    resolver = LinkTreeResolver()
    
    total_updated = 0
    all_found_urls = []
    
    try:
        for account_file in account_files:
            updated, found_urls = process_account_file(account_file, driver, resolver)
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
            for url_data in urls[:5]:
                logger.info(f"    @{url_data['instagram']} → {url_data['final_domain']}")
            if len(urls) > 5:
                logger.info(f"    ... and {len(urls) - 5} more")
                
    finally:
        driver.quit()
        logger.info("\nBrowser closed")

if __name__ == "__main__":
    main()
