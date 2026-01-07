#!/usr/bin/env python3
"""
Generate final re-enrichment scripts for marked files.
"""
import json
from pathlib import Path

ENRICHMENT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
REENRICH_DIR = ENRICHMENT_BASE / "final_reenrichment_batches"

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
    
    print(f"Final re-enrichment: {{len(targets)}} targets for Account {account_id}...")
    
    # Initialize client
    client = LinkedInBatchClient(
        account_id={account_id},
        output_dir="/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_{account_id}"
    )
    
    # Process targets
    client.process_targets(targets)
    
    print(f"\\nFinal re-enrichment complete for Account {account_id}!")

if __name__ == "__main__":
    main()
'''

def main():
    print("Generating final re-enrichment scripts...\n")
    
    batch_files = list(REENRICH_DIR.glob("account_*_final_reenrich.json"))
    
    for batch_file in batch_files:
        # Extract account ID
        account_id = batch_file.stem.replace("account_", "").replace("_final_reenrich", "")
        
        # Generate script
        script_content = SCRIPT_TEMPLATE.format(
            batch_file=str(batch_file),
            account_id=account_id
        )
        
        script_file = ENRICHMENT_BASE / f"final_reenrich_{account_id}.py"
        with open(script_file, 'w') as f:
            f.write(script_content)
        
        script_file.chmod(0o755)
        print(f"Created: {script_file.name}")
    
    print(f"\n{'='*60}")
    print(f"Final re-enrichment scripts generated!")
    print(f"Total scripts: {len(batch_files)}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
