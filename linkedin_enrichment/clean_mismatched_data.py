#!/usr/bin/env python3
"""
Clean up files where the website was changed to email domain.
These files have employee/company data for the WRONG company.
We'll clear that data and mark them for potential re-enrichment.
"""
import json
from pathlib import Path

OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")

def clean_mismatched_file(filepath):
    """Remove incorrect company data from files with mismatched domains."""
    try:
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        # Only process if there's a linkedin_company_website (indicates mismatch)
        if not data.get('linkedin_company_website'):
            return False
        
        # Store the wrong company info for reference
        wrong_company = {
            'name': data.get('name'),
            'linkedin_url': data.get('url'),
            'website': data.get('linkedin_company_website')
        }
        
        # Clear all LinkedIn company-specific data
        fields_to_clear = [
            'employee_count', 'follower_count', 'about', 'location',
            'url', 'industry', 'type', 'specialties', 'company_size',
            'headquarters', 'founded', 'locations', 'employees', 'similar_pages'
        ]
        
        for field in fields_to_clear:
            if field in data:
                data[field] = None if field != 'employees' and field != 'similar_pages' and field != 'locations' else []
        
        # Update name to indicate this needs re-enrichment
        if data.get('name'):
            data['name'] = data['name'] + ' [NEEDS RE-ENRICHMENT]'
        
        # Add metadata about the cleanup
        data['enrichment_status'] = 'domain_corrected_needs_reenrichment'
        data['previous_wrong_company'] = wrong_company
        data['cleanup_timestamp'] = '2026-01-05 08:40:00'
        
        # Save cleaned file
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4)
        
        return True
    
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return False

def main():
    print("Cleaning mismatched company data...\n")
    
    cleaned_count = 0
    total_processed = 0
    
    for account_dir in OUTPUT_BASE.glob('account_*'):
        account_cleaned = 0
        
        for json_file in account_dir.glob('*.json'):
            total_processed += 1
            if clean_mismatched_file(json_file):
                cleaned_count += 1
                account_cleaned += 1
        
        if account_cleaned > 0:
            account_id = account_dir.name.replace('account_', '')
            print(f"Account {account_id}: Cleaned {account_cleaned} mismatched files")
    
    print(f"\n{'='*60}")
    print(f"Cleanup Complete!")
    print(f"Total files processed: {total_processed}")
    print(f"Files cleaned (wrong company data removed): {cleaned_count}")
    print(f"{'='*60}")
    print(f"\nThese {cleaned_count} files now have:")
    print(f"  ✓ Correct website domain (from email)")
    print(f"  ✓ Customer metadata preserved (id, email, etc.)")
    print(f"  ✗ Employee/company data removed (was for wrong company)")
    print(f"  → Marked for re-enrichment if needed")

if __name__ == "__main__":
    main()
