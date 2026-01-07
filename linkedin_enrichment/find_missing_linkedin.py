#!/usr/bin/env python3
"""
Generate a list of websites from account_165_data.json that we couldn't find LinkedIn pages for.
"""
import json
from pathlib import Path

# Load source data
SOURCE_FILE = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/account_165_data.json"
OUTPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165")

with open(SOURCE_FILE, 'r') as f:
    source_data = json.load(f)

# Get all customer IDs from source
all_targets = source_data['details']
all_ids = {entry['id'] for entry in all_targets}

# Get all customer IDs that have enriched files
enriched_ids = set()
for json_file in OUTPUT_DIR.glob("*.json"):
    try:
        with open(json_file, 'r') as f:
            data = json.load(f)
        enriched_ids.add(data.get('customer_id'))
    except:
        pass

# Find missing IDs
missing_ids = all_ids - enriched_ids

# Get details for missing entries
missing_entries = []
for entry in all_targets:
    if entry['id'] in missing_ids:
        missing_entries.append({
            'id': entry['id'],
            'name': entry.get('name', 'N/A'),
            'website': entry.get('website', 'N/A'),
            'email': entry.get('email', 'N/A'),
            'instagram': entry.get('instagram', 'N/A')
        })

# Sort by ID
missing_entries.sort(key=lambda x: x['id'])

print(f"Total targets in source: {len(all_targets)}")
print(f"Successfully enriched: {len(enriched_ids)}")
print(f"Missing LinkedIn pages: {len(missing_entries)}")
print("\n" + "="*100)
print(f"{'ID':<6} | {'Name':<40} | {'Website':<50}")
print("="*100)

for entry in missing_entries:
    name = (entry['name'][:40] if entry['name'] else 'N/A')
    website = (entry['website'][:50] if entry['website'] else 'N/A')
    print(f"{entry['id']:<6} | {name:<40} | {website:<50}")

print("="*100)

# Save to CSV for easy reference
import csv
csv_file = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/missing_linkedin_pages.csv"
with open(csv_file, 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['id', 'name', 'website', 'email', 'instagram'])
    writer.writeheader()
    writer.writerows(missing_entries)

print(f"\nSaved to: {csv_file}")
