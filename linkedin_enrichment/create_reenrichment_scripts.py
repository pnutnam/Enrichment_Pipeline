#!/usr/bin/env python3
"""
Generate re-enrichment scripts for all accounts with corrected domains.
"""
import json
from pathlib import Path

ENRICHMENT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
REENRICH_DIR = ENRICHMENT_BASE / "reenrichment_batches"

SCRIPT_TEMPLATE = '''#!/usr/bin/env python3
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
    batch_file = Path("{batch_file}")
    with open(batch_file) as f:
        targets = json.load(f)
    
    print(f"Re-enriching {{len(targets)}} targets for Account {account_id}...")
    
    # Initialize client
    client = LinkedInBatchClient(
        account_id={account_id},
        output_dir="/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_{account_id}"
    )
    
    # Process targets
    client.process_targets(targets)
    
    print(f"\\nRe-enrichment complete for Account {account_id}!")

if __name__ == "__main__":
    main()
'''

def main():
    print("Generating re-enrichment scripts...\n")
    
    batch_files = list(REENRICH_DIR.glob("account_*_reenrich.json"))
    
    for batch_file in batch_files:
        # Extract account ID
        account_id = batch_file.stem.replace("account_", "").replace("_reenrich", "")
        
        # Generate script
        script_content = SCRIPT_TEMPLATE.format(
            batch_file=str(batch_file),
            account_id=account_id
        )
        
        script_file = ENRICHMENT_BASE / f"reenrich_linkedin_{account_id}.py"
        with open(script_file, 'w') as f:
            f.write(script_content)
        
        script_file.chmod(0o755)
        print(f"Created: {script_file.name}")
    
    print(f"\n{'='*60}")
    print(f"Re-enrichment scripts generated!")
    print(f"Total scripts: {len(batch_files)}")
    print(f"{'='*60}")
    print(f"\nTo run re-enrichment:")
    print(f"cd {ENRICHMENT_BASE}")
    for batch_file in sorted(batch_files):
        account_id = batch_file.stem.replace("account_", "").replace("_reenrich", "")
        print(f"/home/nate/.gemini/antigravity/scratch/linkedin_scraper/venv/bin/python3 reenrich_linkedin_{account_id}.py")

if __name__ == "__main__":
    main()
