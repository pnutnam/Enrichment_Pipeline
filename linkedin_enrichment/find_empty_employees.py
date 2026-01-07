#!/usr/bin/env python3
import json
import os
from pathlib import Path

# Directory containing the enriched files
ACCOUNT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165")

# Find all files with empty employees array
files_to_rescrape = []

for json_file in ACCOUNT_DIR.glob("*.json"):
    try:
        with open(json_file, 'r') as f:
            data = json.load(f)
        
        # Check if employees array is empty
        if not data.get('employees') or len(data.get('employees', [])) == 0:
            files_to_rescrape.append({
                'file': json_file.name,
                'url': data.get('url'),
                'customer_id': data.get('customer_id'),
                'name': data.get('name'),
                'original_website': data.get('original_website')
            })
    except Exception as e:
        print(f"Error reading {json_file}: {e}")

print(f"Found {len(files_to_rescrape)} files with no employees:")
print("-" * 80)

for item in files_to_rescrape:
    print(f"ID: {item['customer_id']:5} | {item['name'][:40]:40} | {item['file']}")

print("-" * 80)
print(f"\nTotal to rescrape: {len(files_to_rescrape)}")

# Save the list for the rescrape script
output_file = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/rescrape_targets.json")
with open(output_file, 'w') as f:
    json.dump(files_to_rescrape, f, indent=2)

print(f"\nSaved rescrape targets to: {output_file}")
