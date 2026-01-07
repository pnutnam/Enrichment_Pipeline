#!/usr/bin/env python3
"""
Step 3: Create and run LinkedIn enrichment for all remaining accounts
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "/home/nate/.gemini/antigravity/scratch/linkedin_scraper")

ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
EXTRACTION_FILE = ENRICHMENT_DIR / "remaining_accounts_extraction.json"
REMAINING_ACCOUNTS = [191, 172, 170, 164, 159, 153, 151]

# Template for enrichment script
ENRICHMENT_TEMPLATE = '''#!/usr/bin/env python3
import sys
import json
from pathlib import Path

sys.path.insert(0, "/home/nate/.gemini/antigravity/scratch/linkedin_scraper")
from batch_client import LinkedInBatchClient

ACCOUNT_ID = {account_id}
DATA_FILE = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/account_{account_id}_data.json"
OUTPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_{account_id}"

def main():
    print(f"Starting LinkedIn enrichment for Account {{ACCOUNT_ID}}")
    
    with open(DATA_FILE, 'r') as f:
        data = json.load(f)
    
    customers = data['details']
    print(f"Loaded {{len(customers)}} customers")
    
    # Filter customers with website or email domain
    targets = []
    for customer in customers:
        if customer.get('website'):
            targets.append(customer)
        elif customer.get('email') and '@' in customer['email']:
            domain = customer['email'].split('@')[1]
            if domain not in ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']:
                targets.append(customer)
    
    print(f"Found {{len(targets)}} customers with website or valid email domain")
    
    client = LinkedInBatchClient(
        account_id=ACCOUNT_ID,
        output_dir=OUTPUT_DIR
    )
    
    print(f"\\nStarting enrichment...")
    results = client.process_targets(targets)
    
    print(f"\\n{{'='*80}}")
    print(f"Enrichment Complete for Account {{ACCOUNT_ID}}")
    print(f"{{'='*80}}")
    print(f"Total processed: {{len(results)}}")
    print(f"Output directory: {{OUTPUT_DIR}}")

if __name__ == "__main__":
    main()
'''

def create_enrichment_script(account_id):
    """Create enrichment script for account"""
    script_content = ENRICHMENT_TEMPLATE.format(account_id=account_id)
    script_file = ENRICHMENT_DIR / f"enrich_linkedin_{account_id}_auto.py"
    
    with open(script_file, 'w') as f:
        f.write(script_content)
    
    script_file.chmod(0o755)
    return script_file

def main():
    print("="*80)
    print("STEP 3: Creating LinkedIn Enrichment Scripts")
    print("="*80)
    
    # Load extraction data to get target counts
    with open(EXTRACTION_FILE, 'r') as f:
        extraction_data = json.load(f)
    
    scripts = []
    for account_id in REMAINING_ACCOUNTS:
        data = extraction_data.get(str(account_id), {})
        total_targets = data.get('with_website', 0) + data.get('with_email_domain', 0)
        
        print(f"\nAccount {account_id}: {total_targets} targets")
        script_file = create_enrichment_script(account_id)
        scripts.append((account_id, script_file, total_targets))
        print(f"  Created: {script_file.name}")
    
    print(f"\n{'='*80}")
    print("All enrichment scripts created!")
    print(f"{'='*80}")
    print(f"Total accounts: {len(scripts)}")
    print(f"Total targets: {sum(s[2] for s in scripts)}")
    
    # Save script list
    script_list = ENRICHMENT_DIR / "enrichment_scripts_list.json"
    with open(script_list, 'w') as f:
        json.dump([{
            'account_id': s[0],
            'script': str(s[1]),
            'targets': s[2]
        } for s in scripts], f, indent=2)
    
    print(f"\nScript list saved to: {script_list}")

if __name__ == "__main__":
    main()
