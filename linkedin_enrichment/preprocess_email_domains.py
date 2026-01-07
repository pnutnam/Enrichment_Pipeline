#!/usr/bin/env python3
"""
Preprocessing step: Extract custom domains from email addresses and populate website field.
This improves LinkedIn discovery by giving more targets a searchable domain.
"""
import json
from pathlib import Path
import re

# Generic email providers to exclude
GENERIC_PROVIDERS = {
    'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'aol.com',
    'icloud.com', 'mail.com', 'protonmail.com', 'zoho.com', 'yandex.com',
    'gmx.com', 'live.com', 'msn.com', 'me.com', 'mac.com'
}

def extract_domain_from_email(email):
    """Extract domain from email address"""
    if not email or '@' not in email:
        return None
    
    try:
        domain = email.split('@')[1].lower().strip()
        return domain if domain else None
    except:
        return None

def is_custom_domain(domain):
    """Check if domain is a custom domain (not a generic provider)"""
    if not domain:
        return False
    return domain not in GENERIC_PROVIDERS

def process_account_file(account_file):
    """Process a single account JSON file"""
    print(f"\nProcessing: {account_file.name}")
    
    with open(account_file, 'r') as f:
        data = json.load(f)
    
    details = data.get('details', [])
    updated_count = 0
    
    for customer in details:
        # Skip if already has a website
        if customer.get('website') and customer['website'].strip():
            continue
        
        # Check if has email
        email = customer.get('email')
        if not email:
            continue
        
        # Extract domain
        domain = extract_domain_from_email(email)
        if not domain or not is_custom_domain(domain):
            continue
        
        # Update website field with domain
        customer['website'] = f"https://{domain}"
        updated_count += 1
        print(f"  Updated customer {customer['id']}: {email} -> {domain}")
    
    # Save updated file
    if updated_count > 0:
        with open(account_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        # Update summary stats
        data['with_website'] = sum(1 for c in details if c.get('website') and c['website'].strip())
        
        with open(account_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    print(f"  Updated {updated_count} customers with email domains")
    return updated_count

def main():
    enrichment_dir = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
    
    # Find all account data files
    account_files = sorted(enrichment_dir.glob("account_*_data.json"))
    
    if not account_files:
        print("No account data files found!")
        return
    
    print("="*80)
    print("Email Domain to Website Preprocessing")
    print("="*80)
    print(f"Found {len(account_files)} account files")
    
    total_updated = 0
    
    for account_file in account_files:
        updated = process_account_file(account_file)
        total_updated += updated
    
    print("\n" + "="*80)
    print(f"TOTAL: Updated {total_updated} customers across {len(account_files)} accounts")
    print("="*80)
    
    # Show summary
    print("\nUpdated account summaries:")
    for account_file in account_files:
        with open(account_file, 'r') as f:
            data = json.load(f)
        account_id = account_file.stem.split('_')[1]
        print(f"  Account {account_id}: {data.get('with_website', 0)} customers now have websites")

if __name__ == "__main__":
    main()
