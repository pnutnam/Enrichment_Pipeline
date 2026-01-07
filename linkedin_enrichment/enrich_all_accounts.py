#!/usr/bin/env python3
"""
Master enrichment script for all 8 accounts.
Processes accounts sequentially using proven indirect navigation method.
Based on successful Account 165 approach (74% success rate).
"""
import sys
import subprocess
from pathlib import Path

# Accounts to process
ACCOUNTS = [191, 172, 170, 164, 159, 153, 151, 142]

ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
VENV_PYTHON = "/home/nate/.gemini/antigravity/scratch/linkedin_scraper/.venv/bin/python"

def create_enrichment_script(account_id):
    """Create enrichment script for a specific account"""
    script_content = f'''#!/usr/bin/env python3
"""
LinkedIn enrichment for Account {account_id}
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
ACCOUNT_ID = {account_id}
INPUT_FILE = ENRICHMENT_DIR / "account_{account_id}_data.json"
OUTPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_{account_id}")

def main():
    # Load source data
    with open(INPUT_FILE, 'r') as f:
        data = json.load(f)
    
    details = data.get('details', [])
    print(f"Loaded {{len(details)}} customers for Account {account_id}")
    
    # Target Selection: Process targets that have a website or a valid name
    targets = [
        {{
            **entry,  # Preserve all source fields
            "customer_id": entry["id"],
            "account_id": ACCOUNT_ID
        }}
        for entry in details
        if (entry.get("website") and entry["website"].strip()) or 
           (entry.get("name") and entry["name"] not in ["N/A", ""])
    ]
    
    print(f"Processing {{len(targets)}} targets with website or name")
    
    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # Run enrichment with indirect navigation
    client = LinkedInBatchClient(account_id=ACCOUNT_ID, output_dir=str(OUTPUT_DIR))
    results = client.process_targets(targets)
    
    print(f"\\nEnrichment complete for Account {account_id}:")
    print(f"  Processed: {{results['processed']}}")
    print(f"  Found: {{results['found']}}")
    print(f"  Matches: {{results['matches']}}")

if __name__ == "__main__":
    main()
'''
    
    script_file = ENRICHMENT_DIR / f"enrich_linkedin_{account_id}.py"
    with open(script_file, 'w') as f:
        f.write(script_content)
    
    print(f"Created: {script_file}")
    return script_file

def run_enrichment(account_id):
    """Run enrichment for a specific account"""
    script_file = ENRICHMENT_DIR / f"enrich_linkedin_{account_id}.py"
    log_file = ENRICHMENT_DIR / f"enrichment_{account_id}.log"
    
    print(f"\\n{'='*80}")
    print(f"Starting enrichment for Account {account_id}")
    print(f"Log file: {log_file}")
    print(f"{'='*80}\\n")
    
    # Run in background and save to log
    cmd = f"{VENV_PYTHON} {script_file} > {log_file} 2>&1"
    result = subprocess.run(cmd, shell=True)
    
    if result.returncode == 0:
        print(f"✓ Account {account_id} enrichment completed successfully")
    else:
        print(f"✗ Account {account_id} enrichment failed (check {log_file})")
    
    return result.returncode

def main():
    print("Multi-Account LinkedIn Enrichment")
    print("="*80)
    print(f"Processing {len(ACCOUNTS)} accounts sequentially")
    print("Using indirect navigation (Google search) for best results")
    print("="*80)
    
    # Create all enrichment scripts
    print("\\nCreating enrichment scripts...")
    for account_id in ACCOUNTS:
        create_enrichment_script(account_id)
    
    print(f"\\nCreated {len(ACCOUNTS)} enrichment scripts")
    
    # Ask user if they want to run all now
    print("\\n" + "="*80)
    print("Ready to start enrichment")
    print("="*80)
    print("\\nThis will process all 8 accounts sequentially.")
    print("Estimated time: 2-4 hours depending on target count")
    print("\\nYou can also run individual accounts manually:")
    for account_id in ACCOUNTS:
        print(f"  python enrich_linkedin_{account_id}.py")
    
    response = input("\\nStart enrichment for all accounts now? (y/n): ")
    
    if response.lower() == 'y':
        results = {{}}
        for account_id in ACCOUNTS:
            returncode = run_enrichment(account_id)
            results[account_id] = "success" if returncode == 0 else "failed"
        
        print("\\n" + "="*80)
        print("ENRICHMENT SUMMARY")
        print("="*80)
        for account_id, status in results.items():
            status_symbol = "✓" if status == "success" else "✗"
            print(f"{status_symbol} Account {account_id}: {status}")
    else:
        print("\\nEnrichment scripts created. Run them manually when ready.")

if __name__ == "__main__":
    main()
