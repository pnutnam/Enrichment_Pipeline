import pandas as pd
import sys
import os
import logging
import json
import traceback
from pathlib import Path
from urllib.parse import urlparse

# Add linkedin_scraper to sys.path to import its modules
BASE_DIR = Path('/home/nate/.gemini/antigravity/scratch')
SCRAPER_PATH = BASE_DIR / "linkedin_scraper"
if str(SCRAPER_PATH) not in sys.path:
    sys.path.append(str(SCRAPER_PATH))

# Add linkedin_enrichment to sys.path for ddg_search and env_shim
ENRICHMENT_PATH = BASE_DIR / "linkedin_enrichment"
if str(ENRICHMENT_PATH) not in sys.path:
    sys.path.append(str(ENRICHMENT_PATH))

from modules.scraper import LinkedInScraper
from env_shim import setup_env

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Constants
CONTACTS_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"
CSV_PATH = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/account_215_missing_linkedin.csv"

def normalize_domain(url):
    """Extract root domain from URL."""
    if not url:
        return ""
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

def verify_website_match(target_website, scraped_website):
    """Check if the scraped website domain matches the target domain."""
    if not scraped_website:
        return False
    target = normalize_domain(target_website)
    scraped = normalize_domain(scraped_website)
    logger.info(f"      -> Comparison: CSV Target [{target}] vs Scraped [{scraped}]")
    if not target or not scraped:
        return False
    return target == scraped or target in scraped or scraped in target

def process_scraping():
    # Initialize environment
    setup_env()
    
    # Read CSV
    if not os.path.exists(CSV_PATH):
        logger.error(f"CSV file not found: {CSV_PATH}")
        return

    df = pd.read_csv(CSV_PATH)
    
    # Ensure columns exist
    for col in ['matched', 'scrape_status', 'employee_count', 'scraped_name']:
        if col not in df.columns:
            df[col] = ""

    scraper = LinkedInScraper()
    os.makedirs(CONTACTS_DIR, exist_ok=True)
    
    # Filter for rows that have a linkedin_url and haven't been scraped successfully yet
    mask = (df['linkedin_url'].notna()) & (df['linkedin_url'] != "") & (df['scrape_status'] != 'success')
    total_to_process = mask.sum()
    
    logger.info(f"Ready to scrape {total_to_process} LinkedIn pages.")

    count = 0
    for index, row in df.iterrows():
        linkedin_url = row['linkedin_url']
        if pd.isna(linkedin_url) or linkedin_url == "" or row['scrape_status'] == 'success':
            continue
            
        # Use resolved_website if available (for Linktree/aggregators)
        target_website = row['resolved_website'] if pd.notna(row.get('resolved_website')) and row.get('resolved_website') != "" else row['website']
        domain = normalize_domain(target_website)
        
        count += 1
        logger.info(f"[{count}/{total_to_process}] Scraping Index {index}: {linkedin_url} (Domain: {domain})")
        
        try:
            data = scraper.scrape_company_page(linkedin_url, search_domain=domain)
            
            if not data or not (data.get('name') or data.get('employees')):
                 logger.warning(f"  [FAILED] No meaningful data returned.")
                 df.at[index, 'scrape_status'] = 'failed_no_data'
                 df.at[index, 'matched'] = 'No'
            else:
                scraped_site = data.get('website')
                scraped_name = data.get('name', 'Unknown')
                is_match = verify_website_match(target_website, scraped_site)
                
                df.at[index, 'matched'] = 'Yes' if is_match else 'No'
                df.at[index, 'scraped_name'] = scraped_name
                df.at[index, 'employee_count'] = len(data.get('employees', []))
                
                if is_match:
                    logger.info(f"  [MATCHED] {scraped_name} - Found {len(data['employees'])} employees.")
                    df.at[index, 'scrape_status'] = 'success'
                    
                    # Save JSON
                    output_filename = f"{domain.replace('.', '_')}_linkedin_data.json"
                    output_path = os.path.join(CONTACTS_DIR, output_filename)
                    with open(output_path, "w", encoding='utf-8') as f:
                        json.dump(data, f, indent=4, ensure_ascii=False)
                    logger.info(f"    -> Saved to {output_filename}")
                else:
                    logger.warning(f"  [MISMATCH] Scraped name: {scraped_name}, Site: {scraped_site}")
                    df.at[index, 'scrape_status'] = 'mismatch'
                    
        except Exception as e:
            logger.error(f"  [CRITICAL ERROR] Scraping {linkedin_url}: {e}")
            logger.error(traceback.format_exc())
            df.at[index, 'scrape_status'] = f'error: {str(e)[:50]}'
            df.at[index, 'matched'] = 'No'

        # Save CSV progress after each successful/failed row
        df.to_csv(CSV_PATH, index=False)

    logger.info(f"Batch scraping complete. Processed: {count}")

if __name__ == "__main__":
    process_scraping()
