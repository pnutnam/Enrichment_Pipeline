import sys
import json
import logging
from pathlib import Path

# Add scraper path
SCRAPER_PATH = "/home/nate/.gemini/antigravity/scratch/linkedin_scraper"
if SCRAPER_PATH not in sys.path:
    sys.path.append(SCRAPER_PATH)

try:
    from batch_client import LinkedInBatchClient
except ImportError as e:
    print(f"Error importing LinkedInBatchClient: {e}")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Constants
ENUM_JSON = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/account_165_data.json")
OUTPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165"
ACCOUNT_ID = 165

def get_existing_customer_ids():
    ids = set()
    output_path = Path(OUTPUT_DIR)
    if not output_path.exists(): return ids
    for f in output_path.glob("*.json"):
        try:
            with open(f, 'r') as j:
                data = json.load(j)
                if 'customer_id' in data:
                    ids.add(data['customer_id'])
        except:
            pass
    return ids

def enrich(limit=None):
    if not ENUM_JSON.exists():
        logger.error(f"Input file not found: {ENUM_JSON}")
        return

    with open(ENUM_JSON, 'r') as f:
        full_data = json.load(f)

    details = full_data.get('details', [])
    # Target Selection: Process all targets that have a website or a valid name (RESCRAPING enabled)
    targets = [
        r for r in details 
        if (r.get('website') and r.get('website').strip()) or (r.get('name') and r.get('name') != "N/A")
    ]
    
    logger.info(f"Found {len(targets)} targets for LinkedIn enrichment in {ENUM_JSON.name} (Rescraping all).")
    
    if not targets:
        logger.info("No targets left to process.")
        return

    # Use the unified Batch Client
    client = LinkedInBatchClient(account_id=ACCOUNT_ID, output_dir=OUTPUT_DIR)
    results = client.process_targets(targets, limit=limit)
    
    logger.info(f"Batch execution complete: {results}")

if __name__ == "__main__":
    limit_arg = int(sys.argv[1]) if len(sys.argv) > 1 else None
    enrich(limit=limit_arg)
