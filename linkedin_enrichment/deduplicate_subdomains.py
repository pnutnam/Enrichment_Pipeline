import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime

OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
ACCOUNTS = [142, 165, 191, 172, 170, 164, 159, 153, 151]

def extract_root_domain(domain):
    """
    Extract root domain, stripping subdomains.
    email.anthropic.com → anthropic.com
    mail.notion.so → notion.so
    updates.starlingbank.com → starlingbank.com
    """
    if not domain:
        return None
    
    # Clean the domain first
    domain = domain.lower().strip()
    domain = domain.replace("https://", "").replace("http://", "")
    domain = domain.split("/")[0].split(":")[0]
    
    # Split by dots
    parts = domain.split('.')
    
    # Handle common TLDs
    if len(parts) >= 2:
        # For .co.uk, .com.au, etc. (two-part TLDs)
        if len(parts) >= 3 and parts[-2] in ['co', 'com', 'org', 'net', 'ac', 'gov']:
            # Keep last 3 parts: example.co.uk
            return '.'.join(parts[-3:])
        else:
            # Keep last 2 parts: example.com
            return '.'.join(parts[-2:])
    
    return domain

def merge_customer_data(files_data):
    """
    Merge multiple customer records that point to the same LinkedIn company.
    Keep the best enrichment data and track all customer IDs.
    """
    # Find the file with the most complete LinkedIn data
    best_enrichment = None
    best_score = -1
    
    for data in files_data:
        score = 0
        if data.get('employees'): score += len(data.get('employees', []))
        if data.get('about'): score += 10
        if data.get('company_size'): score += 5
        if data.get('industry'): score += 3
        
        if score > best_score:
            best_score = score
            best_enrichment = data
    
    if not best_enrichment:
        best_enrichment = files_data[0]
    
    # Collect all customer IDs and metadata
    customer_ids = []
    customer_metadata = []
    
    for data in files_data:
        cust_id = data.get('id') or data.get('customer_id')
        if cust_id:
            if cust_id not in customer_ids:
                customer_ids.append(cust_id)
            customer_metadata.append({
                'customer_id': cust_id,
                'name': data.get('name'),
                'email': data.get('email') or data.get('gmail'),
                'website': data.get('website'),
                'instagram': data.get('instagram'),
                'linkedin': data.get('linkedin')
            })
    
    # Create merged record
    merged = best_enrichment.copy()
    merged['customer_ids'] = customer_ids
    merged['customer_metadata'] = customer_metadata
    merged['merge_timestamp'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    merged['merged_from_count'] = len(files_data)
    
    return merged

def deduplicate_account(account_id):
    """Deduplicate files within a single account using root domain matching."""
    account_dir = OUTPUT_BASE / f"account_{account_id}"
    
    if not account_dir.exists():
        return 0, 0
    
    # Group files by root domain
    by_domain = defaultdict(list)
    
    for json_file in account_dir.glob("*.json"):
        try:
            with open(json_file) as f:
                data = json.load(f)
            
            # Try multiple domain sources
            domain = data.get('resolved_website') or data.get('website') or ''
            root_domain = extract_root_domain(domain)
            
            if root_domain:
                by_domain[root_domain].append({
                    'file': json_file,
                    'data': data
                })
        except Exception as e:
            print(f"Error reading {json_file}: {e}")
    
    # Find and merge duplicates
    duplicates_found = 0
    files_removed = 0
    
    for domain, file_list in by_domain.items():
        if len(file_list) > 1:
            duplicates_found += 1
            
            # Merge the data
            merged_data = merge_customer_data([f['data'] for f in file_list])
            
            # Keep the first file, delete the rest
            primary_file = file_list[0]['file']
            
            # Save merged data to primary file
            with open(primary_file, 'w') as f:
                json.dump(merged_data, f, indent=4)
            
            # Delete duplicate files
            for f in file_list[1:]:
                f['file'].unlink()
                files_removed += 1
            
            print(f"  Merged {len(file_list)} files for {domain} → {primary_file.name}")
    
    return duplicates_found, files_removed

def main():
    print("Enhanced deduplication (stripping subdomains)...\n")
    
    total_duplicates = 0
    total_removed = 0
    
    for account_id in ACCOUNTS:
        print(f"Account {account_id}:")
        dups, removed = deduplicate_account(account_id)
        
        if dups > 0:
            print(f"  ✓ Found {dups} duplicate root domains, removed {removed} files")
            total_duplicates += dups
            total_removed += removed
        else:
            print(f"  ✓ No duplicates found")
    
    print(f"\n{'='*60}")
    print(f"Enhanced Deduplication Complete!")
    print(f"Total duplicate root domains merged: {total_duplicates}")
    print(f"Total files removed: {total_removed}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
