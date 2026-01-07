#!/usr/bin/env python3
"""
Comprehensive domain correction and re-enrichment preparation:
1. Update ALL files to use email domain as website (if valid)
2. Clear LinkedIn data where domain changed
3. Generate re-enrichment batches
"""
import json
from pathlib import Path
from collections import defaultdict

OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
ENRICHMENT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
ACCOUNTS = [142, 165, 191, 172, 170, 164, 159, 153, 151]

GENERIC_DOMAINS = {
    'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'icloud.com',
    'aol.com', 'mail.com', 'protonmail.com', 'zoho.com', 'yandex.com',
    'live.com', 'msn.com', 'googlemail.com', 'me.com', 'mac.com'
}

def extract_email_domain(email):
    """Extract domain from email address."""
    if not email or '@' not in email:
        return None
    domain = email.split('@')[-1].strip().lower()
    return domain if domain not in GENERIC_DOMAINS else None

def process_file_for_reenrichment(filepath):
    """
    Process a file:
    1. Set website to email domain if available
    2. Clear LinkedIn data if domain changed
    3. Return whether it needs re-enrichment
    """
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        # Get email domain
        email_domain = None
        if data.get('email'):
            email_domain = extract_email_domain(data['email'])
        elif data.get('gmail'):
            email_domain = extract_email_domain(data['gmail'])
        
        if not email_domain:
            return None  # No valid email domain, skip
        
        # Get current website
        current_website = data.get('website', '').lower().strip()
        
        # Check if we need to update
        needs_update = current_website != email_domain
        
        if needs_update:
            # Store original LinkedIn data before clearing
            original_linkedin_company = data.get('url', '')
            
            # Update website to email domain
            data['website'] = email_domain
            
            # Clear all LinkedIn company data
            fields_to_clear = [
                'employee_count', 'follower_count', 'about', 'location',
                'url', 'industry', 'type', 'specialties', 'company_size',
                'headquarters', 'founded', 'locations', 'employees', 'similar_pages'
            ]
            
            for field in fields_to_clear:
                if field in data:
                    if field in ['employees', 'similar_pages', 'locations']:
                        data[field] = []
                    else:
                        data[field] = None
            
            # Mark for re-enrichment
            data['enrichment_status'] = 'needs_reenrichment'
            data['original_linkedin_company'] = original_linkedin_company
            data['domain_corrected_timestamp'] = '2026-01-05 08:41:00'
            
            # Save
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=4)
            
            # Return data for re-enrichment batch
            return {
                'id': data.get('id') or data.get('customer_id'),
                'account_id': data.get('account_id'),
                'name': data.get('name', '').replace(' [NEEDS RE-ENRICHMENT]', ''),
                'website': email_domain,
                'email': data.get('email') or data.get('gmail')
            }
        
        return None
    
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return None

def main():
    print("Processing all accounts for domain correction and re-enrichment...\n")
    
    reenrichment_batches = defaultdict(list)
    total_processed = 0
    total_needs_reenrichment = 0
    
    for account_id in ACCOUNTS:
        account_dir = OUTPUT_BASE / f"account_{account_id}"
        
        if not account_dir.exists():
            continue
        
        account_count = 0
        
        for json_file in account_dir.glob("*.json"):
            total_processed += 1
            result = process_file_for_reenrichment(json_file)
            
            if result:
                reenrichment_batches[account_id].append(result)
                account_count += 1
                total_needs_reenrichment += 1
        
        if account_count > 0:
            print(f"Account {account_id}: {account_count} files need re-enrichment")
    
    # Save re-enrichment batches
    reenrich_dir = ENRICHMENT_BASE / "reenrichment_batches"
    reenrich_dir.mkdir(exist_ok=True)
    
    for account_id, targets in reenrichment_batches.items():
        batch_file = reenrich_dir / f"account_{account_id}_reenrich.json"
        with open(batch_file, 'w') as f:
            json.dump(targets, f, indent=2)
        print(f"  → Saved {len(targets)} targets to {batch_file.name}")
    
    print(f"\n{'='*60}")
    print(f"Domain Correction Complete!")
    print(f"Total files processed: {total_processed}")
    print(f"Files needing re-enrichment: {total_needs_reenrichment}")
    print(f"{'='*60}")
    print(f"\nNext steps:")
    print(f"1. Re-enrichment batches saved to: {reenrich_dir}")
    print(f"2. Run re-enrichment scripts to fetch correct LinkedIn data")
    print(f"3. Updated files will have correct company/employee information")

if __name__ == "__main__":
    main()
