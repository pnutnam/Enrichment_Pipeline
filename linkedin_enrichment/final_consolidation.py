#!/usr/bin/env python3
import json
import os
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
# Use the same accounts as processed
ACCOUNTS = [142, 165, 191, 172, 170, 164, 159, 153, 151]

def get_safe_domain(domain):
    if not domain:
        return "unknown"
    # Basic normalization to match typical filename patterns
    return domain.lower().replace("https://", "").replace("http://", "").split("/")[0].replace('.', '_').replace('/', '_')

def main():
    print("Starting Deep Consolidation...")
    
    overall_summary = {
        "total_targets": 0,
        "enriched": 0,
        "failed": 0,
        "success_rate": 0.0,
        "by_account": {}
    }

    all_results = []

    for account_id in ACCOUNTS:
        # 1. Load targets for this account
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
            print(f"Warning: No targets found for Account {account_id}")
            continue

        account_enriched = 0
        account_targets = len(targets)
        overall_summary["total_targets"] += account_targets
        
        account_dir = OUTPUT_BASE / f"account_{account_id}"
        if not account_dir.exists():
            print(f"Warning: Account directory {account_dir} does not exist")
            overall_summary["by_account"][account_id] = {"targets": account_targets, "enriched": 0, "success_rate": 0.0}
            continue

        # Pre-index files in account directory for faster matching
        files = list(account_dir.glob("*.json"))
        file_map_id = defaultdict(list)
        for f in files:
            name = f.stem
            if "_" in name:
                parts = name.split("_")
                last_part = parts[-1]
                if last_part.isdigit():
                    file_map_id[last_part].append(f)
        
        for target in targets:
            customer_id = str(target.get("customer_id") or target.get("id"))
            domain = target.get("website")
            if not domain and target.get("email"):
                domain = target["email"].split("@")[-1]
            
            safe_domain = get_safe_domain(domain)
            
            found = False
            found_path = ""
            
            # 1. Try matching by ID (most reliable)
            if customer_id in file_map_id:
                found = True
                found_path = str(file_map_id[customer_id][0])
            
            # 2. Try matching by domain variation (for baseline files)
            if not found:
                patterns = [
                    f"{safe_domain}_linkedin_data.json",
                    f"{safe_domain.replace('_', '.')}_linkedin_data.json"
                ]
                for p in patterns:
                    p_path = account_dir / p
                    if p_path.exists():
                        found = True
                        found_path = str(p_path)
                        break
            
            # 3. Last ditch: try domain_None (from our typo run)
            if not found:
                p_none = account_dir / f"{safe_domain}_None.json"
                if p_none.exists():
                    found = True
                    found_path = str(p_none)

            status = "Success" if found else "Failed"
            if found:
                account_enriched += 1
            
            all_results.append({
                "account_id": account_id,
                "customer_id": customer_id,
                "name": target.get("name"),
                "domain": domain,
                "status": status,
                "file": found_path
            })

        overall_summary["enriched"] += account_enriched
        overall_summary["failed"] += (account_targets - account_enriched)
        overall_summary["by_account"][account_id] = {
            "targets": account_targets,
            "enriched": account_enriched,
            "success_rate": (account_enriched / account_targets * 100) if account_targets > 0 else 0
        }
        
    overall_summary["success_rate"] = (overall_summary["enriched"] / overall_summary["total_targets"] * 100)

    # Save final report
    final_output = {
        "summary": overall_summary,
        "results": all_results
    }
    
    with open(BASE_DIR / "final_consolidated_report.json", "w") as f:
        json.dump(final_output, f, indent=2)

    print("\nFINAL ENRICHMENT SUMMARY (ALL ACCOUNTS)")
    print("="*60)
    print(f"{'Account':<10} | {'Enriched':<10} / {'Total':<10} | {'Success %':<10}")
    print("-" * 60)
    
    sorted_accounts = sorted(overall_summary["by_account"].items())
    for acc, stats in sorted_accounts:
        print(f"{acc:<10} | {stats['enriched']:>10} / {stats['targets']:<10} | {stats['success_rate']:>9.1f}%")
    
    print("-" * 60)
    print(f"{'OVERALL':<10} | {overall_summary['enriched']:>10} / {overall_summary['total_targets']:<10} | {overall_summary['success_rate']:>9.1f}%")
    print("="*60)

if __name__ == "__main__":
    main()
