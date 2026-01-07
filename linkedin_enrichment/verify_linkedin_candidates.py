import pandas as pd
import sys
import os
import logging
import time
import re
from pathlib import Path
from urllib.parse import urlparse
from bs4 import BeautifulSoup

# Add necessary paths for imports
BASE_DIR = Path('/home/nate/.gemini/antigravity/scratch')
sys.path.append(str(BASE_DIR / 'linkedin_scraper'))
sys.path.append(str(BASE_DIR / 'linkedin_enrichment'))

from ddg_search import ddg_search
from modules.scraper import LinkedInScraper
from modules.driver_utils import get_driver
from proxy_pool import get_random_proxy
from env_shim import setup_env

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Constants
CSV_PATH = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/account_215_missing_linkedin.csv"

def normalize_domain(url):
    """Extract root domain from URL."""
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

def verify_match(target_website, scraped_website):
    if not scraped_website: return False
    target = normalize_domain(target_website)
    scraped = normalize_domain(scraped_website)
    return target == scraped or target in scraped or scraped in target

from resolve_aggregator_urls import is_platform_url, resolve_actual_website

def process_discovery():
    setup_env()
    df = pd.read_csv(CSV_PATH)
    
    # 0. CLEANUP: Clear results for platform URLs to ensure fresh re-resolution
    def clear_platform_results(row):
        if is_platform_url(row.get('website')):
            row['matched'] = None
            row['linkedin_url'] = None
            row['scrape_status'] = None
            row['discovery_method'] = None
            row['resolved_website'] = ""
        return row
    
    df = df.apply(clear_platform_results, axis=1)
    df.to_csv(CSV_PATH, index=False)
    
    # Ensure resolved_website column exists
    if 'resolved_website' not in df.columns:
        df['resolved_website'] = ""

    # Selection criteria: ONLY platform URLs that need fixing or re-verification
    def should_process(row):
        site = str(row.get('website', ''))
        return is_platform_url(site)

    mask = df.apply(should_process, axis=1)
    total_to_process = mask.sum()
    
    logger.info(f"Starting multi-result verification for {total_to_process} domains (Aggregator resolution enabled).")

    count = 0
    for index, row in df.iterrows():
        if not should_process(row):
            continue
            
        target_website = row['website']
        
        # --- Pre-flight Resolution ---
        working_domain = normalize_domain(target_website)
        
        if is_platform_url(target_website):
            logger.info(f"  [PLATFORM DETECTED] Resolving actual website for {target_website}...")
            resolved_site = resolve_actual_website(target_website)
            if resolved_site:
                working_domain = normalize_domain(resolved_site)
                logger.info(f"  [PIVOT] Resolved business domain: {working_domain}")
                df.at[index, 'resolved_website'] = resolved_site
            else:
                logger.warning(f"  [SKIP] Failed to resolve business website from platform link.")
                df.at[index, 'matched'] = "No"
                df.at[index, 'scrape_status'] = "unresolved_platform"
                df.to_csv(CSV_PATH, index=False)
                continue
        
        count += 1
        logger.info(f"[{count}/{total_to_process}] Verifying candidates for: {working_domain}")
        
        # 1. Search DDG for up to 5 candidates
        try:
            results = ddg_search(f"{working_domain}", limit=5)
            candidates = [r['url'] for r in results]
        except Exception as e:
            logger.error(f"  Search failed: {e}")
            continue

        if not candidates:
            logger.warning(f"  No candidates found via search.")
            df.at[index, 'matched'] = "No"
            df.at[index, 'discovery_method'] = "failed"
            df.to_csv(CSV_PATH, index=False)
            continue

        match_found = False
        scraper = LinkedInScraper()
        
        for i, url in enumerate(candidates):
            logger.info(f"  Checking Candidate {i+1}/{len(candidates)}: {url}")
            proxy = get_random_proxy()
            driver = None
            try:
                driver = get_driver(proxy=proxy)
                # Visit the page
                driver.get(url)
                time.sleep(3) # Wait for load
                
                # Check for website match
                soup = BeautifulSoup(driver.page_source, 'html.parser')
                
                # Use the scraper logic to find the website
                def get_detail_link(label_pattern):
                    all_dts = soup.find_all('dt')
                    for dt in all_dts:
                        if re.search(label_pattern, dt.get_text(strip=True), re.IGNORECASE):
                            dd = dt.find_next_sibling('dd')
                            if dd:
                                link = dd.find('a', href=True)
                                if link: return link.get('href')
                                return dd.get_text(strip=True)
                    return None
                
                scraped_site = get_detail_link(r"Website")
                if not scraped_site:
                    # Fallback meta search
                    site_link = soup.find('a', href=True, attrs={'aria-label': re.compile(r'Visit company website|External link', re.IGNORECASE)})
                    if site_link: scraped_site = site_link.get('href')

                # Clean the URL (remove trailing text or handle LinkedIn redirects)
                if scraped_site:
                    # Remove anything after "External link" if it was text-scraped
                    scraped_site = re.split(r'External link', scraped_site, flags=re.IGNORECASE)[0].strip()
                    
                    if "linkedin.com/redir/redirect" in scraped_site:
                        from urllib.parse import parse_qs
                        qs = parse_qs(urlparse(scraped_site).query)
                        if 'url' in qs: scraped_site = qs['url'][0]

                if verify_match(working_domain, scraped_site):
                    logger.info(f"  [MATCH FOUND] -> {url}")
                    df.at[index, 'linkedin_url'] = url
                    df.at[index, 'matched'] = "Yes"
                    df.at[index, 'discovery_method'] = "ddg_verified"
                    match_found = True
                    break
                else:
                    logger.info(f"  No match for this candidate (Scraped site: {scraped_site})")
            except Exception as e:
                logger.warning(f"  Error checking candidate {url}: {e}")
            finally:
                if driver: driver.quit()
        
        if not match_found:
            logger.warning(f"  No valid LinkedIn match found among top 5 results for {working_domain}")
            df.at[index, 'matched'] = "No"
            
        # Save progress after each domain
        df.to_csv(CSV_PATH, index=False)

    logger.info("Multi-result discovery complete.")

if __name__ == "__main__":
    process_discovery()
