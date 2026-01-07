import pandas as pd
import sys
import os
import logging
import json
import traceback
import time
from pathlib import Path
from urllib.parse import urlparse

# Add necessary paths for imports
BASE_DIR = Path('/home/nate/.gemini/antigravity/scratch')
sys.path.append(str(BASE_DIR / 'linkedin_scraper'))
sys.path.append(str(BASE_DIR / 'linkedin_enrichment'))

from modules.scraper import LinkedInScraper
from modules.search import search_linkedin_urls
from ddg_search import ddg_search
from env_shim import setup_env

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Constants
CSV_PATH = "/home/nate/.gemini/antigravity/scratch/monumetric_client/acct_219_final.csv"
CONTACTS_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"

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

def process_discovery(limit=None):
    setup_env()
    if not os.path.exists(CSV_PATH):
        logger.error(f"CSV not found: {CSV_PATH}")
        return

    df = pd.read_csv(CSV_PATH)
    
    # Ensure columns exist
    for col in ['linkedin_url', 'matched', 'scrape_status', 'discovery_method']:
        if col not in df.columns:
            df[col] = ""

    os.makedirs(CONTACTS_DIR, exist_ok=True)
    scraper = LinkedInScraper()
    
    # Filter for rows that haven't been successfully scraped
    mask = (df['scrape_status'] != 'success')
    pending = df[mask]
    if limit:
        pending = pending.head(limit)
    
    total_to_process = len(pending)
    logger.info(f"Starting discovery & scraping for {total_to_process} targets.")

    count = 0
    for index, row in pending.iterrows():
        count += 1
        target_website = row['website']
        customer_id = row['customer_id']
        account_id = row['account_id']
        
        if pd.isna(target_website) or target_website == "":
            logger.warning(f"[{count}/{total_to_process}] Skipping empty website at index {index}")
            continue

        domain = normalize_domain(target_website)
        logger.info(f"[{count}/{total_to_process}] Processing: {domain} (CID: {customer_id})")
        
        # 1. DISCOVERY
        linkedin_url = None
        discovery_method = ""
        
        # Try Google first (usually best for company root)
        try:
            # Explicitly search for company pages
            query = f"site:linkedin.com/company {domain}"
            google_urls = search_linkedin_urls(query, limit=5, is_domain=True)
            for url in google_urls:
                if "/company/" in url:
                    linkedin_url = url
                    discovery_method = "google"
                    break
        except Exception as e:
            logger.warning(f"  Google search failed: {e}")

        # Fallback to DDG
        if not linkedin_url:
            try:
                query = f"site:linkedin.com/company {domain}"
                ddg_res = ddg_search(query, limit=5)
                for res in ddg_res:
                    url = res['url']
                    if "/company/" in url:
                        linkedin_url = url
                        discovery_method = "ddg"
                        break
            except Exception as e:
                logger.warning(f"  DDG search failed: {e}")

        if not linkedin_url:
            logger.warning(f"  No LinkedIn URL found for {domain}")
            df.at[index, 'scrape_status'] = 'failed_discovery'
            df.at[index, 'linkedin_url'] = ''
            df.at[index, 'discovery_method'] = ''
            df.to_csv(CSV_PATH, index=False)
            continue

        # 2. SCRAPING & VERIFICATION
        try:
            logger.info(f"  Scraping: {linkedin_url}")
            data = scraper.scrape_company_page(linkedin_url, search_domain=domain)
            
            if not data or not (data.get('name') or data.get('employees')):
                logger.warning(f"  [FAILED] No meaningful data returned.")
                df.at[index, 'scrape_status'] = 'failed_no_data'
                df.at[index, 'matched'] = 'No'
                df.at[index, 'linkedin_url'] = ''
                df.at[index, 'discovery_method'] = ''
            else:
                scraped_site = data.get('website')
                is_match = verify_match(target_website, scraped_site)
                
                # INJECT IDs as requested
                data['customer_id'] = int(customer_id)
                data['account_id'] = int(account_id)
                
                if is_match:
                    logger.info(f"  [MATCHED] {data.get('name')} - Saving JSON.")
                    df.at[index, 'matched'] = 'Yes'
                    df.at[index, 'scrape_status'] = 'success'
                    df.at[index, 'linkedin_url'] = linkedin_url
                    df.at[index, 'discovery_method'] = discovery_method
                    
                    # Save JSON
                    output_filename = f"{domain.replace('.', '_')}_linkedin_data.json"
                    output_path = os.path.join(CONTACTS_DIR, output_filename)
                    with open(output_path, "w", encoding='utf-8') as f:
                        json.dump(data, f, indent=4, ensure_ascii=False)
                else:
                    logger.warning(f"  [MISMATCH] Scraped site: {scraped_site}. Clearing guess.")
                    df.at[index, 'matched'] = 'No'
                    df.at[index, 'scrape_status'] = 'mismatch'
                    df.at[index, 'linkedin_url'] = ''
                    df.at[index, 'discovery_method'] = ''
                    
        except Exception as e:
            logger.error(f"  [ERROR] Scraping {linkedin_url}: {e}")
            df.at[index, 'scrape_status'] = f'error: {str(e)[:50]}'

        # Save progress after each row
        df.to_csv(CSV_PATH, index=False)
        time.sleep(1) # Polite delay

    logger.info("Discovery and scraping batch complete.")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    
    process_discovery(limit=args.limit)
