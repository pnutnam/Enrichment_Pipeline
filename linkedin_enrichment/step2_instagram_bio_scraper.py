#!/usr/bin/env python3
"""
Step 2: Extract websites from Instagram bios for new customers
Uses browser-based scraping with authentication (per SCRAPING_INSIGHTS.md)
"""
import json
import sys
import time
from pathlib import Path

# Add scraper path
sys.path.append("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")

from extract_instagram_urls_browser import (
    scrape_bio_url_selenium,
    instagram_login,
    LinkTreeResolver
)
from driver_utils import get_driver

# Paths
ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
PLAN_FILE = ENRICHMENT_DIR / "website_extraction_plan.json"

# Instagram credentials
INSTAGRAM_USERNAME = "pnutnam2@gmail.com"
INSTAGRAM_PASSWORD = "EQU1yfz7cyn.gbn*ejk"

def scrape_instagram_bios(account_id, instagram_customers, limit=None):
    """Scrape Instagram bios for customers"""
    print(f"\n{'='*80}")
    print(f"Scraping Instagram bios for Account {account_id}")
    print(f"{'='*80}")
    
    if limit:
        instagram_customers = instagram_customers[:limit]
    
    print(f"Processing {len(instagram_customers)} Instagram accounts...")
    
    # Initialize driver and login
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
            # Scrape bio URL
            bio_url = scrape_bio_url_selenium(instagram, driver)
            
            if bio_url:
                # Resolve if it's a landing page
                # LinkTreeResolver.resolve_url returns Dict with 'website_links' and 'social_links'
                final_url = bio_url  # Default to bio_url
                try:
                    resolved = resolver.resolve_url(bio_url)
                    website_links = resolved.get('website_links', [])
                    if website_links:
                        final_url = website_links[0]
                except Exception as e:
                    # If resolver fails (403, timeout, etc.), just use the bio_url as-is
                    pass  # final_url already set to bio_url
                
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
            
            time.sleep(3)  # Rate limiting
            
        except KeyboardInterrupt:
            print("\n\nInterrupted by user")
            break
        except Exception as e:
            print(f"  ✗ Error: {e}")
            # Continue to next customer even if this one fails
            continue
    
    driver.quit()
    return results

def main():
    # Load plan
    with open(PLAN_FILE, 'r') as f:
        plan = json.load(f)
    
    all_results = {}
    
    for account_id in ['142', '165']:
        instagram_customers = plan[account_id]['with_instagram']
        
        if not instagram_customers:
            print(f"No Instagram customers for Account {account_id}")
            continue
        
        # Run scraping on ALL customers (no limit)
        print(f"\n{'='*80}")
        print(f"Processing {len(instagram_customers)} Instagram accounts for Account {account_id}")
        print(f"{'='*80}")
        
        results = scrape_instagram_bios(int(account_id), instagram_customers, limit=None)
        all_results[account_id] = results
    
    # Save results
    output_file = ENRICHMENT_DIR / "instagram_bio_extraction_results.json"
    with open(output_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    # Summary
    print(f"\n{'='*80}")
    print("INSTAGRAM BIO SCRAPING SUMMARY")
    print(f"{'='*80}")
    
    total_processed = 0
    total_found = 0
    
    for account_id, results in all_results.items():
        found = len([r for r in results if r.get('final_url')])
        total_processed += len(results)
        total_found += found
        print(f"Account {account_id}: {found}/{len(results)} URLs found ({found*100//len(results) if results else 0}%)")
    
    print(f"\nTotal: {total_found}/{total_processed} URLs extracted ({total_found*100//total_processed if total_processed else 0}%)")
    print(f"\nResults saved to: {output_file}")

if __name__ == "__main__":
    main()
