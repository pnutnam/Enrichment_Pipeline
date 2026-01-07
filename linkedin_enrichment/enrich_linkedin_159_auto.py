#!/usr/bin/env python3
import sys
import json
from pathlib import Path

sys.path.insert(0, "/home/nate/.gemini/antigravity/scratch/linkedin_scraper")
from batch_client import LinkedInBatchClient

ACCOUNT_ID = 159
DATA_FILE = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/account_159_data.json"
OUTPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_159"

def main():
    print(f"Starting LinkedIn enrichment for Account {ACCOUNT_ID}")
    
    with open(DATA_FILE, 'r') as f:
        data = json.load(f)
    
    customers = data['details']
    print(f"Loaded {len(customers)} customers")
    
    # Filter customers with website or email domain
    targets = []
    for customer in customers:
        if customer.get('website'):
            targets.append(customer)
        elif customer.get('email') and '@' in customer['email']:
            domain = customer['email'].split('@')[1]
            if domain not in ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']:
                targets.append(customer)
    
    print(f"Found {len(targets)} customers with website or valid email domain")
    
    client = LinkedInBatchClient(
        account_id=ACCOUNT_ID,
        output_dir=OUTPUT_DIR
    )
    
    print(f"\nStarting enrichment...")
    results = client.process_targets(targets)
    
    print(f"\n{'='*80}")
    print(f"Enrichment Complete for Account {ACCOUNT_ID}")
    print(f"{'='*80}")
    print(f"Total processed: {len(results)}")
    print(f"Output directory: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
