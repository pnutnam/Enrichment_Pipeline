import sys
import json
import logging
import os
from pathlib import Path

# Add paths
BASE_DIR = Path('/home/nate/.gemini/antigravity/scratch')
sys.path.append(str(BASE_DIR / 'linkedin_scraper'))
sys.path.append(str(BASE_DIR / 'linkedin_enrichment'))

from batch_client import LinkedInBatchClient

# Config
ENUM_JSON = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/account_165_data.json")
# Separate output dir for test to avoid collision
OUTPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165_test"

def test_proxies_ddg():
    # Setup logging to file and console
    log_file = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/test_165_proxies.log"
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, mode='w'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    logger = logging.getLogger(__name__)

    if not ENUM_JSON.exists():
        logger.error(f"Input file not found: {ENUM_JSON}")
        return

    with open(ENUM_JSON, 'r') as f:
        data = json.load(f)

    # Pick the first few targets. 
    # We'll skip the empty one (index 2) to get 3 meaningful tests
    details = data.get('details', [])
    targets = []
    for i, d in enumerate(details):
        if d.get('website') or d.get('name') != "N/A":
            targets.append(d)
        if len(targets) >= 3:
            break
            
    logger.info(f"Targets for test: {[t.get('name') for t in targets]}")

    client = LinkedInBatchClient(account_id=165, output_dir=OUTPUT_DIR)
    results = client.process_targets(targets)
    
    logger.info(f"Test batch complete: {results}")
    
    # Check one file for content preservation
    test_files = list(Path(OUTPUT_DIR).glob("*.json"))
    if test_files:
        with open(test_files[0], 'r') as f:
            content = json.load(f)
            logger.info(f"Verification - Fields in {test_files[0].name}: {list(content.keys())}")
            if 'instagram' in content:
                logger.info("   -> [SUCCESS] instagram field preserved.")
            else:
                logger.warning("   -> [FAILURE] instagram field missing!")

if __name__ == "__main__":
    test_proxies_ddg()
