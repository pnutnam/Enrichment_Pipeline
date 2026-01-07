#!/usr/bin/env python3
"""
Step 2: Instagram bio scraping for remaining accounts
"""
import json
import sys
import time
from pathlib import Path

sys.path.append("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
sys.path.append("/home/nate/.gemini/antigravity/scratch/instagram_scraper")

from extract_instagram_urls_browser import scrape_bio_url_selenium, instagram_login
from link_tree_resolver import LinkTreeResolver
from driver_utils import get_driver

ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
EXTRACTION_FILE = ENRICHMENT_DIR / "remaining_accounts_extraction.json"
INSTAGRAM_USERNAME = "pnutnam2@gmail.com"
INSTAGRAM_PASSWORD = "EQU1yfz7cyn.gbn*ejk"

def scrape_instagram_for_account(account_id, instagram_customers):
    """Scrape Instagram bios for one account"""
    print(f"\n{'='*80}")
    print(f"Scraping Instagram for Account {account_id}")
    print(f"{'='*80}")
    print(f"Processing {len(instagram_customers)} Instagram accounts...")
    
    driver = get_driver()
    if not instagram_login(driver, INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD):
        print("Failed to login to Instagram")
        driver.quit()
        return []
    
    resolver = LinkTreeResolver()
    results = []
    
    for i, customer in enumerate(instagram_customers, 1):
        cid = customer['id']
        name = customer.get('name', 'N/A')
        instagram = customer['instagram']
        
        print(f"\n[{i}/{len(instagram_customers)}] {name} (@{instagram})")
        
        try:
            bio_url = scrape_bio_url_selenium(instagram, driver)
            
            if bio_url:
                final_url = bio_url
                try:
                    resolved = resolver.resolve_url(bio_url)
                    website_links = resolved.get('website_links', [])
                    if website_links:
                        final_url = website_links[0]
                except:
                    pass
                
                results.append({
                    'customer_id': cid,
                    'name': name,
                    'instagram': instagram,
                    'bio_url': bio_url,
                    'final_url': final_url,
                    'is_landing_page': bio_url != final_url
                })
                
                print(f"  ✓ Found: {final_url}")
                if bio_url != final_url:
                    print(f"    (Resolved from {bio_url})")
            else:
                print(f"  ✗ No bio URL found")
            
            time.sleep(3)
            
        except KeyboardInterrupt:
            print("\n\nInterrupted by user")
            break
        except Exception as e:
            print(f"  ✗ Error: {e}")
            continue
    
    driver.quit()
    return results

def main():
    print("="*80)
    print("STEP 2: Instagram Bio Scraping for Remaining Accounts")
    print("="*80)
    
    # Load extraction results
    with open(EXTRACTION_FILE, 'r') as f:
        extraction_data = json.load(f)
    
    all_results = {}
    
    for account_id, data in extraction_data.items():
        instagram_customers = data.get('instagram_customers', [])
        
        if not instagram_customers:
            print(f"\nAccount {account_id}: No Instagram accounts to scrape")
            all_results[account_id] = []
            continue
        
        results = scrape_instagram_for_account(account_id, instagram_customers)
        all_results[account_id] = results
    
    # Save results
    output_file = ENRICHMENT_DIR / "remaining_accounts_instagram_results.json"
    with open(output_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    # Summary
    print(f"\n{'='*80}")
    print("INSTAGRAM SCRAPING SUMMARY")
    print(f"{'='*80}")
    
    total_found = 0
    total_processed = 0
    
    for account_id, results in all_results.items():
        found = len([r for r in results if r.get('final_url')])
        total_found += found
        total_processed += len(results)
        if results:
            print(f"Account {account_id}: {found}/{len(results)} URLs found")
    
    print(f"\nTotal: {total_found}/{total_processed} URLs extracted")
    print(f"Results saved to: {output_file}")

if __name__ == "__main__":
    main()
