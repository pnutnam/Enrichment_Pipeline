import json
import os
from pathlib import Path

def get_current_stats():
    base_dir = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
    accounts = [142, 151, 153, 159, 164, 165, 170, 172, 191]
    stats = {}

    for acc_id in accounts:
        acc_dir = base_dir / f"account_{acc_id}"
        if not acc_dir.exists():
            continue
        
        total_files = 0
        with_linkedin = 0
        with_verified_emails = 0
        total_emails = 0
        with_websites = 0

        for json_file in acc_dir.glob("*.json"):
            total_files += 1
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
                
                # LinkedIn Profile
                if data.get('url') or data.get('linkedin'):
                    with_linkedin += 1
                
                # Websites
                if data.get('website') or data.get('resolved_website'):
                    with_websites += 1
                
                # Verified Emails
                has_verified = False
                emp_emails = 0
                for emp in data.get('employees', []):
                    if emp.get('email') and '@' in emp.get('email'):
                        has_verified = True
                        emp_emails += 1
                
                if has_verified:
                    with_verified_emails += 1
                    total_emails += emp_emails
            except:
                pass
        
        stats[str(acc_id)] = {
            "total_enriched": total_files,
            "with_linkedin": with_linkedin,
            "with_websites": with_websites,
            "with_verified_emails": with_verified_emails,
            "total_emails": total_emails
        }
    
    return stats

if __name__ == "__main__":
    current = get_current_stats()
    
    # Load Before Stats
    before_path = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/all_accounts_summary.json"
    with open(before_path, 'r') as f:
        before_data = json.load(f)["accounts"]
    
    print(json.dumps({
        "before": before_data,
        "after": current
    }, indent=2))
