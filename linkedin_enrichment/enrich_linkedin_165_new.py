#!/usr/bin/env python3
"""
LinkedIn enrichment for Account 165
Uses LinkedInBatchClient with indirect navigation
Preserves all source fields and metadata
"""
import sys
import json
from pathlib import Path

# Add scraper to path
sys.path.insert(0, "/home/nate/.gemini/antigravity/scratch/linkedin_scraper")

from batch_client import LinkedInBatchClient

# Configuration
ACCOUNT_ID = 165
DATA_FILE = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/account_165_data.json"
OUTPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165"

def main():
    print(f"Starting LinkedIn enrichment for Account {ACCOUNT_ID}")
    
    # Load customer data
    with open(DATA_FILE, 'r') as f:
        data = json.load(f)
    
    customers = data['details']
    print(f"Loaded {len(customers)} customers")
    
    # Filter customers with website or email domain
    targets = []
    for customer in customers:
        # Has website
        if customer.get('website'):
            targets.append(customer)
        # Has email with valid domain (not generic)
        elif customer.get('email') and '@' in customer['email']:
            domain = customer['email'].split('@')[1]
            # Skip generic domains
            if domain not in ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']:
                targets.append(customer)
    
    print(f"Found {len(targets)} customers with website or valid email domain")
    
    # Initialize batch client
    client = LinkedInBatchClient(
        account_id=ACCOUNT_ID,
        output_dir=OUTPUT_DIR
    )
    
    # Run enrichment
    print(f"\nStarting enrichment...")
    results = client.process_targets(targets)
    
    print(f"\n{'='*80}")
    print(f"Enrichment Complete for Account {ACCOUNT_ID}")
    print(f"{'='*80}")
    print(f"Total processed: {len(results)}")
    print(f"Output directory: {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
