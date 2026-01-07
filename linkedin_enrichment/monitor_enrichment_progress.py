#!/usr/bin/env python3
"""
Monitor enrichment progress for all accounts
"""
import json
import time
from pathlib import Path
from datetime import datetime

ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
ACCOUNTS = [142, 165, 191, 172, 170, 164, 159, 153, 151]

def count_json_files(account_id):
    """Count JSON files for an account"""
    account_dir = OUTPUT_BASE / f"account_{account_id}"
    if not account_dir.exists():
        return 0
    return len(list(account_dir.glob("*.json")))

def get_target_count(account_id):
    """Get target count from extraction data"""
    if account_id in [142, 165]:
        # These were processed separately
        if account_id == 142:
            return 197
        else:
            return 176
    
    extraction_file = ENRICHMENT_DIR / "remaining_accounts_extraction.json"
    if not extraction_file.exists():
        return 0
    
    with open(extraction_file) as f:
        data = json.load(f)
    
    account_data = data.get(str(account_id), {})
    return account_data.get('with_website', 0) + account_data.get('with_email_domain', 0)

def main():
    print("="*80)
    print(f"ENRICHMENT PROGRESS MONITOR - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    total_files = 0
    total_targets = 0
    
    print(f"\n{'Account':<10} {'Files':<10} {'Target':<10} {'Progress':<15} {'Status'}")
    print("-"*80)
    
    for account_id in ACCOUNTS:
        files = count_json_files(account_id)
        target = get_target_count(account_id)
        
        total_files += files
        total_targets += target
        
        if target > 0:
            progress_pct = (files / target) * 100
            progress_bar = "█" * int(progress_pct / 10) + "░" * (10 - int(progress_pct / 10))
            status = "✓ Complete" if files >= target else "⏳ Running"
        else:
            progress_pct = 0
            progress_bar = "░" * 10
            status = "⚠ No targets"
        
        print(f"{account_id:<10} {files:<10} {target:<10} {progress_bar} {progress_pct:>5.1f}%  {status}")
    
    print("-"*80)
    overall_pct = (total_files / total_targets * 100) if total_targets > 0 else 0
    print(f"{'TOTAL':<10} {total_files:<10} {total_targets:<10} {'':15} {overall_pct:>5.1f}%")
    
    print(f"\n{'='*80}")
    print(f"Overall Progress: {total_files}/{total_targets} customers enriched ({overall_pct:.1f}%)")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
