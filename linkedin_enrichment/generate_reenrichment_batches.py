#!/usr/bin/env python3
"""
Generate re-enrichment batches from files marked for re-enrichment.
"""
import json
from pathlib import Path
from collections import defaultdict

OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
ENRICHMENT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
ACCOUNTS = [142, 165, 191, 172, 170, 164, 159, 153, 151]

def main():
    print("Generating re-enrichment batches from marked files...\n")
    
    reenrichment_batches = defaultdict(list)
    
    for account_id in ACCOUNTS:
        account_dir = OUTPUT_BASE / f"account_{account_id}"
        
        if not account_dir.exists():
            continue
        
        for json_file in account_dir.glob("*.json"):
            try:
                with open(json_file) as f:
                    data = json.load(f)
                
                # Check if marked for re-enrichment
                status = data.get('enrichment_status', '')
                if 'needs_reenrichment' in status.lower() or 'needs re-enrichment' in data.get('name', '').lower():
                    reenrichment_batches[account_id].append({
                        'id': data.get('id') or data.get('customer_id'),
                        'account_id': data.get('account_id'),
                        'name': data.get('name', '').replace(' [NEEDS RE-ENRICHMENT]', ''),
                        'website': data.get('website'),
                        'email': data.get('email') or data.get('gmail')
                    })
            except Exception as e:
                print(f"Error reading {json_file}: {e}")
    
    # Save batches
    reenrich_dir = ENRICHMENT_BASE / "reenrichment_batches"
    reenrich_dir.mkdir(exist_ok=True)
    
    total_targets = 0
    for account_id, targets in reenrichment_batches.items():
        if targets:
            batch_file = reenrich_dir / f"account_{account_id}_reenrich.json"
            with open(batch_file, 'w') as f:
                json.dump(targets, f, indent=2)
            print(f"Account {account_id}: {len(targets)} targets → {batch_file.name}")
            total_targets += len(targets)
    
    print(f"\n{'='*60}")
    print(f"Re-enrichment batches generated!")
    print(f"Total targets across all accounts: {total_targets}")
    print(f"Batches saved to: {reenrich_dir}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
