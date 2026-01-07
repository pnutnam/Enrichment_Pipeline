#!/usr/bin/env python3
"""
Full enrichment pipeline for remaining accounts
Step 1: Extract email domains and prepare for Instagram scraping
"""
import json
import sys
from pathlib import Path
sys.path.append("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
from service_domain_filter import is_service_domain

ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
REMAINING_ACCOUNTS = [191, 172, 170, 164, 159, 153, 151]

def extract_domain_from_email(email):
    """Extract domain from email, filtering service domains"""
    if not email or '@' not in email:
        return None
    
    if is_service_domain(email):
        return None
    
    domain = email.split('@')[1].lower()
    domain = domain.replace('email.', '').replace('mail.', '').replace('e.', '')
    return domain

def process_account(account_id):
    """Process single account for email domains and Instagram"""
    data_file = ENRICHMENT_DIR / f"account_{account_id}_data.json"
    
    if not data_file.exists():
        print(f"ERROR: {data_file} not found")
        return None
    
    with open(data_file, 'r') as f:
        data = json.load(f)
    
    customers = data['details']
    
    # Categorize customers
    with_website = []
    with_email_domain = []
    with_instagram = []
    
    for customer in customers:
        cid = customer['id']
        name = customer.get('name', 'N/A')
        website = customer.get('website')
        email = customer.get('email')
        instagram = customer.get('instagram')
        
        # Has website
        if website and website not in ['N/A', '', None]:
            with_website.append(customer)
        # Has extractable email domain
        elif email:
            domain = extract_domain_from_email(email)
            if domain:
                customer['extracted_domain'] = domain
                with_email_domain.append(customer)
        
        # Has Instagram (for bio scraping)
        if instagram and instagram not in ['N/A', '', None]:
            with_instagram.append({
                'id': cid,
                'name': name,
                'instagram': instagram
            })
    
    result = {
        'account_id': account_id,
        'total': len(customers),
        'with_website': len(with_website),
        'with_email_domain': len(with_email_domain),
        'with_instagram': len(with_instagram),
        'website_customers': with_website,
        'email_domain_customers': with_email_domain,
        'instagram_customers': with_instagram
    }
    
    return result

def main():
    print("="*80)
    print("STEP 1: Email Domain Extraction for Remaining Accounts")
    print("="*80)
    
    all_results = {}
    total_websites = 0
    total_email_domains = 0
    total_instagram = 0
    
    for account_id in REMAINING_ACCOUNTS:
        print(f"\nProcessing Account {account_id}...")
        result = process_account(account_id)
        
        if result:
            all_results[str(account_id)] = result
            total_websites += result['with_website']
            total_email_domains += result['with_email_domain']
            total_instagram += result['with_instagram']
            
            print(f"  Websites: {result['with_website']}")
            print(f"  Email domains: {result['with_email_domain']}")
            print(f"  Instagram: {result['with_instagram']}")
    
    # Save results
    output_file = ENRICHMENT_DIR / "remaining_accounts_extraction.json"
    with open(output_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    print(f"Total customers with websites: {total_websites}")
    print(f"Total customers with email domains: {total_email_domains}")
    print(f"Total customers with Instagram: {total_instagram}")
    print(f"Total enrichable: {total_websites + total_email_domains}")
    print(f"\nResults saved to: {output_file}")

if __name__ == "__main__":
    main()
