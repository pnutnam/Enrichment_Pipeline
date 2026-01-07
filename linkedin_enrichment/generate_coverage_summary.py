#!/usr/bin/env python3
import json
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
ACCOUNTS = [142, 165, 191, 172, 170, 164, 159, 153, 151]

def main():
    print("Generating Account Summary with Coverage Percentages...\n")
    
    results = []
    
    for account_id in ACCOUNTS:
        # Load targets
        targets = []
        if account_id in [142, 165]:
            data_file = BASE_DIR / f"account_{account_id}_data.json"
            if data_file.exists():
                with open(data_file) as f:
                    targets = json.load(f)["details"]
        else:
            ext_file = BASE_DIR / "remaining_accounts_extraction.json"
            if ext_file.exists():
                with open(ext_file) as f:
                    data = json.load(f)
                    acc_data = data.get(str(account_id), {})
                    targets = acc_data.get("website_customers", []) + acc_data.get("email_domain_customers", [])
        
        if not targets:
            continue
        
        total = len(targets)
        with_website = sum(1 for t in targets if t.get("website"))
        with_email = sum(1 for t in targets if t.get("email"))
        with_instagram = sum(1 for t in targets if t.get("instagram"))
        
        # Count LinkedIn enrichments
        account_dir = OUTPUT_BASE / f"account_{account_id}"
        linkedin_count = 0
        if account_dir.exists():
            # Count all JSON files (excluding any that might be metadata)
            json_files = list(account_dir.glob("*.json"))
            # Filter out any non-enrichment files
            linkedin_count = len([f for f in json_files if not f.name.endswith("_metadata.json")])
        
        results.append({
            "account": account_id,
            "total": total,
            "website": with_website,
            "website_pct": (with_website / total * 100) if total > 0 else 0,
            "email": with_email,
            "email_pct": (with_email / total * 100) if total > 0 else 0,
            "instagram": with_instagram,
            "instagram_pct": (with_instagram / total * 100) if total > 0 else 0,
            "linkedin": linkedin_count,
            "linkedin_pct": (linkedin_count / total * 100) if total > 0 else 0
        })
    
    # Print table
    print(f"{'Account':<10} | {'Total':<8} | {'Website%':<10} | {'Email%':<10} | {'Instagram%':<12} | {'LinkedIn%':<10}")
    print("-" * 90)
    
    total_customers = 0
    total_website = 0
    total_email = 0
    total_instagram = 0
    total_linkedin = 0
    
    for r in results:
        print(f"{r['account']:<10} | {r['total']:<8} | {r['website_pct']:>8.1f}% | {r['email_pct']:>8.1f}% | {r['instagram_pct']:>10.1f}% | {r['linkedin_pct']:>8.1f}%")
        total_customers += r['total']
        total_website += r['website']
        total_email += r['email']
        total_instagram += r['instagram']
        total_linkedin += r['linkedin']
    
    print("-" * 90)
    print(f"{'TOTAL':<10} | {total_customers:<8} | {(total_website/total_customers*100):>8.1f}% | {(total_email/total_customers*100):>8.1f}% | {(total_instagram/total_customers*100):>10.1f}% | {(total_linkedin/total_customers*100):>8.1f}%")
    print("=" * 90)
    
    # Save to JSON
    with open(BASE_DIR / "account_coverage_summary.json", "w") as f:
        json.dump({
            "by_account": results,
            "totals": {
                "customers": total_customers,
                "website": total_website,
                "email": total_email,
                "instagram": total_instagram,
                "linkedin": total_linkedin,
                "website_pct": (total_website/total_customers*100),
                "email_pct": (total_email/total_customers*100),
                "instagram_pct": (total_instagram/total_customers*100),
                "linkedin_pct": (total_linkedin/total_customers*100)
            }
        }, f, indent=2)

if __name__ == "__main__":
    main()
