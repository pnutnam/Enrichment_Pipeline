#!/usr/bin/env python3
"""
Extract websites from email domains and Instagram bios for new customers.
Following SCRAPING_INSIGHTS.md workflow for Accounts 142 and 165.
"""
import json
import re
from pathlib import Path
from urllib.parse import urlparse
import time
from service_domain_filter import is_service_domain

# Paths
ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
OUTPUT_DIR = ENRICHMENT_DIR / "linked_in_contacts"

def load_account_data(account_id):
    """Load account data from JSON"""
    file_path = ENRICHMENT_DIR / f"account_{account_id}_data.json"
    with open(file_path, 'r') as f:
        return json.load(f)

def get_existing_customer_ids(account_id):
    """Get customer IDs that already have JSON files"""
    output_path = OUTPUT_DIR / f"account_{account_id}"
    if not output_path.exists():
        return set()
    
    existing_ids = set()
    for f in output_path.glob("*.json"):
        try:
            with open(f, 'r') as jf:
                data = json.load(jf)
                if 'customer_id' in data:
                    existing_ids.add(data['customer_id'])
        except:
            pass
    return existing_ids

def extract_domain_from_email(email):
    """
    Extract domain from email address.
    Returns None if email is from a service/spam domain.
    Uses comprehensive service_domain_filter.
    """
    if not email or '@' not in email:
        return None
    
    # Check if it's a service domain (filters out spam/subscriptions)
    if is_service_domain(email):
        return None
    
    domain = email.split('@')[1].lower()
    
    # Clean up common email domain patterns
    domain = domain.replace('email.', '').replace('mail.', '').replace('e.', '')
    
    return domain

def categorize_customers(account_data, existing_ids):
    """Categorize customers by data availability"""
    new_customers = []
    
    for customer in account_data['details']:
        cid = customer['id']
        if cid in existing_ids:
            continue  # Already enriched
        
        new_customers.append(customer)
    
    # Categorize
    with_website = []
    with_email_domain = []
    with_instagram = []
    email_only_generic = []
    
    for c in new_customers:
        if c.get('website'):
            with_website.append(c)
        elif c.get('email'):
            domain = extract_domain_from_email(c['email'])
            if domain:
                c['_extracted_domain'] = domain
                with_email_domain.append(c)
            else:
                email_only_generic.append(c)
        
        if c.get('instagram'):
            with_instagram.append(c)
    
    return {
        'total_new': len(new_customers),
        'with_website': with_website,
        'with_email_domain': with_email_domain,
        'with_instagram': with_instagram,
        'email_only_generic': email_only_generic
    }

def main():
    print("="*80)
    print("Website Extraction from Emails and Instagram - Accounts 142 & 165")
    print("="*80)
    
    results = {}
    
    for account_id in [142, 165]:
        print(f"\n{'='*80}")
        print(f"Processing Account {account_id}")
        print(f"{'='*80}")
        
        # Load data
        account_data = load_account_data(account_id)
        existing_ids = get_existing_customer_ids(account_id)
        
        print(f"Total customers in DB: {account_data['total']}")
        print(f"Already enriched: {len(existing_ids)}")
        print(f"New customers: {account_data['total'] - len(existing_ids)}")
        
        # Categorize
        categories = categorize_customers(account_data, existing_ids)
        results[account_id] = categories
        
        print(f"\nCategorization:")
        print(f"  Already have website: {len(categories['with_website'])}")
        print(f"  Can extract from email domain: {len(categories['with_email_domain'])}")
        print(f"  Have Instagram (for bio scraping): {len(categories['with_instagram'])}")
        print(f"  Email only (generic domains): {len(categories['email_only_generic'])}")
        
        # Show samples
        if categories['with_email_domain']:
            print(f"\n  Sample email domains to check:")
            for c in categories['with_email_domain'][:5]:
                print(f"    {c['id']}: {c.get('name', 'N/A')} - {c['_extracted_domain']}")
        
        if categories['with_instagram']:
            print(f"\n  Sample Instagram accounts to scrape:")
            for c in categories['with_instagram'][:5]:
                print(f"    {c['id']}: {c.get('name', 'N/A')} - @{c['instagram']}")
    
    # Summary
    print(f"\n{'='*80}")
    print("SUMMARY - STEP 1: Email Domain Extraction")
    print(f"{'='*80}")
    
    total_email_domains = sum(len(r['with_email_domain']) for r in results.values())
    total_instagram = sum(len(r['with_instagram']) for r in results.values())
    
    print(f"Total customers with extractable email domains: {total_email_domains}")
    print(f"Total customers with Instagram for bio scraping: {total_instagram}")
    
    # Save detailed results
    output_file = ENRICHMENT_DIR / "website_extraction_plan.json"
    
    # Convert to serializable format
    save_data = {}
    for account_id, cats in results.items():
        save_data[str(account_id)] = {
            'total_new': cats['total_new'],
            'with_website': [{'id': c['id'], 'name': c.get('name'), 'website': c.get('website')} 
                           for c in cats['with_website']],
            'with_email_domain': [{'id': c['id'], 'name': c.get('name'), 'email': c.get('email'), 
                                  'domain': c.get('_extracted_domain')} 
                                for c in cats['with_email_domain']],
            'with_instagram': [{'id': c['id'], 'name': c.get('name'), 'instagram': c.get('instagram')} 
                             for c in cats['with_instagram']],
            'counts': {
                'with_website': len(cats['with_website']),
                'with_email_domain': len(cats['with_email_domain']),
                'with_instagram': len(cats['with_instagram']),
                'email_only_generic': len(cats['email_only_generic'])
            }
        }
    
    with open(output_file, 'w') as f:
        json.dump(save_data, f, indent=2)
    
    print(f"\nDetailed plan saved to: {output_file}")
    
    print(f"\n{'='*80}")
    print("NEXT STEPS:")
    print(f"{'='*80}")
    print("1. Update customer records with extracted email domains")
    print("2. Run Instagram bio scraper for customers with Instagram")
    print("3. Run LinkedIn enrichment on updated customer records")

if __name__ == "__main__":
    main()
