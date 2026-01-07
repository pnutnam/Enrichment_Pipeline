#!/usr/bin/env python3
"""
LinkedIn enrichment for Account 153
Uses indirect navigation via Google search for best results (74% success rate)
"""
import sys
import json
from pathlib import Path

# Add paths
SCRAPER_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper')
ENRICHMENT_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_enrichment')
sys.path.append(str(SCRAPER_DIR))
sys.path.append(str(ENRICHMENT_DIR))

from batch_client import LinkedInBatchClient
from env_shim import setup_env
import logging

# Setup
setup_env()
logging.basicConfig(level=logging.INFO)

# Configuration
ACCOUNT_ID = 153
INPUT_FILE = ENRICHMENT_DIR / "account_153_data.json"
OUTPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_153")

def main():
    # Load source data
    with open(INPUT_FILE, 'r') as f:
        data = json.load(f)
    
    details = data.get('details', [])
    print(f"Loaded {len(details)} customers for Account 153")
    
    # Target Selection: Process targets that have a website or a valid name
    targets = [
        {
            **entry,  # Preserve all source fields
            "customer_id": entry["id"],
            "account_id": ACCOUNT_ID
        }
        for entry in details
        if (entry.get("website") and entry["website"].strip()) or 
           (entry.get("name") and entry["name"] not in ["N/A", ""])
    ]
    
    print(f"Processing {len(targets)} targets with website or name")
    
    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Run enrichment with indirect navigation
    client = LinkedInBatchClient(account_id=ACCOUNT_ID, output_dir=str(OUTPUT_DIR))
    results = client.process_targets(targets)
    
    print(f"\nEnrichment complete for Account 153:")
    print(f"  Processed: {results['processed']}")
    print(f"  Found: {results['found']}")
    print(f"  Matches: {results['matches']}")

if __name__ == "__main__":
    main()
