#!/usr/bin/env python3
"""
Clean up website URLs in all enriched JSON files:
1. Normalize all website URLs to root domains only (remove http://, https://, www., paths)
2. If customer has an email domain (not gmail/generic), use that as the website if different
3. Update both 'website' and 'original_website' fields appropriately
"""
import json
import re
from pathlib import Path
from urllib.parse import urlparse

OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
ACCOUNTS = [142, 165, 191, 172, 170, 164, 159, 153, 151]

# Generic email domains that shouldn't be used as websites
GENERIC_DOMAINS = {
    'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'icloud.com',
    'aol.com', 'mail.com', 'protonmail.com', 'zoho.com', 'yandex.com',
    'live.com', 'msn.com', 'googlemail.com', 'me.com', 'mac.com'
}

def extract_root_domain(url_or_domain):
    """Extract just the root domain from a URL or domain string."""
    if not url_or_domain:
        return None
    
    # Clean up the input
    url_str = str(url_or_domain).strip()
    
    # If it doesn't have a scheme, add one temporarily for parsing
    if not url_str.startswith(('http://', 'https://')):
        url_str = 'http://' + url_str
    
    try:
        parsed = urlparse(url_str)
        domain = parsed.netloc or parsed.path.split('/')[0]
        
        # Remove www. prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Remove any trailing slashes or paths
        domain = domain.split('/')[0].split(':')[0]
        
        return domain.lower() if domain else None
    except:
        return None

def extract_email_domain(email):
    """Extract domain from email address."""
    if not email or '@' not in email:
        return None
    
    domain = email.split('@')[-1].strip().lower()
    
    # Don't return generic email domains
    if domain in GENERIC_DOMAINS:
        return None
    
    return domain

def clean_json_file(filepath):
    """Clean a single JSON file."""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        modified = False
        
        # Extract email domain if available
        email_domain = None
        if data.get('email'):
            email_domain = extract_email_domain(data['email'])
        elif data.get('gmail'):  # Some files use 'gmail' field
            email_domain = extract_email_domain(data['gmail'])
        
        # Clean the website field
        if data.get('website'):
            original_website = data['website']
            cleaned_website = extract_root_domain(original_website)
            
            if cleaned_website != original_website:
                data['website'] = cleaned_website
                modified = True
        
        # If we have an email domain and it's different from the website, use it
        if email_domain:
            current_website = data.get('website')
            
            # If website is missing or different from email domain, prioritize email domain
            if not current_website or current_website != email_domain:
                # Store the LinkedIn company website in a separate field if it exists
                if current_website and current_website != email_domain:
                    data['linkedin_company_website'] = current_website
                
                data['website'] = email_domain
                modified = True
        
        # Clean original_website if it exists
        if data.get('original_website'):
            cleaned_original = extract_root_domain(data['original_website'])
            if cleaned_original != data['original_website']:
                data['original_website'] = cleaned_original
                modified = True
        
        # Clean resolved_website if it exists
        if data.get('resolved_website'):
            cleaned_resolved = extract_root_domain(data['resolved_website'])
            if cleaned_resolved != data['resolved_website']:
                data['resolved_website'] = cleaned_resolved
                modified = True
        
        # Save if modified
        if modified:
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=4)
            return True
        
        return False
    
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return False

def main():
    print("Starting website URL cleanup across all accounts...\n")
    
    total_files = 0
    modified_files = 0
    
    for account_id in ACCOUNTS:
        account_dir = OUTPUT_BASE / f"account_{account_id}"
        
        if not account_dir.exists():
            continue
        
        json_files = list(account_dir.glob("*.json"))
        account_modified = 0
        
        for json_file in json_files:
            total_files += 1
            if clean_json_file(json_file):
                modified_files += 1
                account_modified += 1
        
        if account_modified > 0:
            print(f"Account {account_id}: Modified {account_modified}/{len(json_files)} files")
    
    print(f"\n{'='*60}")
    print(f"Cleanup Complete!")
    print(f"Total files processed: {total_files}")
    print(f"Files modified: {modified_files}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
