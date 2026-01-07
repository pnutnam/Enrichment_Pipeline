#!/usr/bin/env python3
import sys
import json
import logging
from pathlib import Path

# Add the linkedin_scraper directory to path
sys.path.insert(0, "/home/nate/.gemini/antigravity/scratch/linkedin_scraper")

from batch_client import LinkedInBatchClient

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s:%(name)s:%(message)s'
)

def main():
    # Load targets
    batch_file = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/final_reenrichment_batches/account_165_final_reenrich.json")
    with open(batch_file) as f:
        targets = json.load(f)
    
    print(f"Final re-enrichment: {len(targets)} targets for Account 165...")
    
    # Initialize client
    client = LinkedInBatchClient(
        account_id=165,
        output_dir="/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165"
    )
    
    # Process targets
    client.process_targets(targets)
    
    print(f"\nFinal re-enrichment complete for Account 165!")

if __name__ == "__main__":
    main()
