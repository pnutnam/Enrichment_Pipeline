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
        logging.FileHandler("enrichment_159_retry.log"),
        logging.StreamHandler()
    ]
)

def main():
    retry_file = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/retry_batches/account_159_retry.json"
    output_dir = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_159"
    
    with open(retry_file, "r") as f:
        targets = json.load(f)
    
    # Process only if website or email domain exists
    valid_targets = [t for t in targets if t.get('website') or t.get('email')]
    
    logging.info(f"Starting retry enrichment for Account 159 with {len(valid_targets)} targets")
    
    client = LinkedInBatchClient(
        account_id=159,
        output_dir=output_dir
    )
    
    # Use indirect navigation and process targets
    # LinkedInBatchClient in the other dir uses 'process_targets' for full flow
    client.process_targets(valid_targets)

if __name__ == "__main__":
    main()