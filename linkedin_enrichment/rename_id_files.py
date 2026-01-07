#!/usr/bin/env python3
"""
Rename all id_*.json files to use domain-based naming convention.
Example: id_2983_linkedin_data.json -> thecasualpint_com_2983.json
"""

import json
import os
import re
from pathlib import Path

def extract_domain_from_website(website):
    """Extract clean domain from website URL"""
    if not website:
        return None
    
    # Remove protocol
    domain = website.replace('https://', '').replace('http://', '')
    # Remove www.
    domain = domain.replace('www.', '')
    # Take first part before /
    domain = domain.split('/')[0]
    # Remove port if present
    domain = domain.split(':')[0]
    
    return domain

def domain_to_filename(domain):
    """Convert domain to filename format (replace . with _)"""
    return domain.replace('.', '_').replace('-', '_')

def rename_id_files(base_dir):
    """Rename all id_*.json files in all account directories"""
    base_path = Path(base_dir)
    renamed_count = 0
    error_count = 0
    
    # Find all id_*.json files
    for json_file in base_path.rglob('id_*.json'):
        try:
            # Read the JSON to get the website and customer_id
            with open(json_file, 'r') as f:
                data = json.load(f)
            
            website = data.get('website') or data.get('resolved_website')
            customer_id = data.get('customer_id') or data.get('id')
            
            if not website or not customer_id:
                print(f"⚠️  Skipping {json_file.name}: missing website or customer_id")
                error_count += 1
                continue
            
            # Extract and clean domain
            domain = extract_domain_from_website(website)
            if not domain:
                print(f"⚠️  Skipping {json_file.name}: could not extract domain from {website}")
                error_count += 1
                continue
            
            # Create new filename
            domain_filename = domain_to_filename(domain)
            new_filename = f"{domain_filename}_{customer_id}.json"
            new_path = json_file.parent / new_filename
            
            # Check if target already exists
            if new_path.exists():
                print(f"⚠️  Skipping {json_file.name}: {new_filename} already exists")
                error_count += 1
                continue
            
            # Rename the file
            json_file.rename(new_path)
            print(f"✓ Renamed: {json_file.name} -> {new_filename}")
            renamed_count += 1
            
        except Exception as e:
            print(f"✗ Error processing {json_file.name}: {e}")
            error_count += 1
    
    return renamed_count, error_count

if __name__ == "__main__":
    base_dir = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"
    
    print("=" * 60)
    print("Renaming id_*.json files to domain-based names")
    print("=" * 60)
    print()
    
    renamed, errors = rename_id_files(base_dir)
    
    print()
    print("=" * 60)
    print(f"✓ Successfully renamed: {renamed} files")
    print(f"✗ Errors/Skipped: {errors} files")
    print("=" * 60)
