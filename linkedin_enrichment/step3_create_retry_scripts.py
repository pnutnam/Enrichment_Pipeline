#!/usr/bin/env python3
import os
from pathlib import Path

RETRY_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/retry_batches")
OUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")

TEMPLATE = """
import sys
import json
import logging
from pathlib import Path

# Fix import path
sys.path.insert(0, "/home/nate/.gemini/antigravity/scratch/linkedin_scraper")
from batch_client import LinkedInBatchClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("enrichment_{account_id}_retry.log"),
        logging.StreamHandler()
    ]
)

def main():
    retry_file = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/retry_batches/account_{account_id}_retry.json"
    output_dir = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_{account_id}"
    
    with open(retry_file, "r") as f:
        targets = json.load(f)
    
    # Process only if website or email domain exists
    valid_targets = [t for t in targets if t.get('website') or t.get('email')]
    
    logging.info(f"Starting retry enrichment for Account {account_id} with {{len(valid_targets)}} targets")
    
    client = LinkedInBatchClient(
        account_id={account_id},
        output_dir=output_dir
    )
    
    # Use indirect navigation and process targets
    # LinkedInBatchClient in the other dir uses 'process_targets' for full flow
    client.process_targets(valid_targets)

if __name__ == "__main__":
    main()
"""

def main():
    retry_files = list(RETRY_DIR.glob("account_*_retry.json"))
    
    for rf in retry_files:
        account_id = rf.name.split("_")[1]
        script_content = TEMPLATE.format(account_id=account_id)
        script_path = OUT_DIR / f"enrich_linkedin_{account_id}_retry.py"
        
        with open(script_path, "w") as f:
            f.write(script_content.strip())
        
        print(f"Created {script_path}")

if __name__ == "__main__":
    main()
