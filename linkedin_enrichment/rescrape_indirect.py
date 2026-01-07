#!/usr/bin/env python3
"""
Rescrape LinkedIn pages using INDIRECT navigation via Google search.
This bypasses the authwall more effectively than direct navigation.
"""
import sys
import json
import logging
from pathlib import Path

# Add paths
SCRAPER_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper')
ENRICHMENT_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_enrichment')
sys.path.append(str(SCRAPER_DIR))
sys.path.append(str(ENRICHMENT_DIR))

from modules.scraper import LinkedInScraper
from env_shim import setup_env
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
RESCRAPE_TARGETS = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/rescrape_targets.json"
OUTPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165")
ACCOUNT_ID = 165

def rescrape_targets():
    setup_env()
    
    # Load targets
    with open(RESCRAPE_TARGETS, 'r') as f:
        targets = json.load(f)
    
    logger.info(f"Starting INDIRECT rescrape of {len(targets)} targets...")
    logger.info("Using Google search navigation to bypass authwall")
    
    scraper = LinkedInScraper()
    results = {"processed": 0, "improved": 0, "failed": 0}
    
    for i, target in enumerate(targets, 1):
        linkedin_url = target.get('url')
        customer_id = target.get('customer_id')
        original_website = target.get('original_website')
        
        if not linkedin_url:
            logger.warning(f"[{i}/{len(targets)}] No LinkedIn URL for ID {customer_id}, skipping")
            continue
        
        logger.info(f"[{i}/{len(targets)}] Rescraping ID {customer_id}: {linkedin_url}")
        
        try:
            # CRITICAL: Do NOT pass a driver - let scraper create its own
            # This ensures it uses _indirect_get (Google search navigation)
            data = scraper.scrape_company_page(
                linkedin_url, 
                search_domain=original_website,
                driver=None  # Let it create its own driver with indirect navigation
            )
            
            if data and (data.get('employees') or data.get('about') or data.get('company_size')):
                # Load original file to preserve all fields
                original_file = OUTPUT_DIR / target['file']
                if original_file.exists():
                    with open(original_file, 'r') as f:
                        original_data = json.load(f)
                    
                    # Merge: start with original, update with new scraped data
                    final_data = original_data.copy()
                    final_data.update(data)
                    final_data['enrichment_timestamp'] = time.strftime("%Y-%m-%d %H:%M:%S")
                    
                    # Save
                    with open(original_file, 'w') as f:
                        json.dump(final_data, f, indent=4)
                    
                    employee_count = len(final_data.get('employees', []))
                    logger.info(f"   ✓ Improved! Now has {employee_count} employees, company_size: {final_data.get('company_size')}")
                    results["improved"] += 1
                else:
                    logger.warning(f"   Original file not found: {original_file}")
            else:
                logger.warning(f"   ✗ Still no data extracted")
                results["failed"] += 1
            
            results["processed"] += 1
            
            # Add delay between requests to avoid detection
            if i < len(targets):
                time.sleep(3)
            
        except Exception as e:
            logger.error(f"   Error scraping {linkedin_url}: {e}")
            results["failed"] += 1
    
    logger.info(f"\n{'='*80}")
    logger.info(f"Indirect Rescrape Complete!")
    logger.info(f"Processed: {results['processed']}")
    logger.info(f"Improved: {results['improved']}")
    logger.info(f"Failed: {results['failed']}")
    logger.info(f"{'='*80}")

if __name__ == "__main__":
    rescrape_targets()
