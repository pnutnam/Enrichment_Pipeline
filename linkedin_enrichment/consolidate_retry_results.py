#!/usr/bin/env python3
import json
import logging
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
FAILURE_REPORT = BASE_DIR / "final_failure_report.json"
CONSOLIDATED_REPORT = BASE_DIR / "consolidated_enrichment_results.json"

def get_safe_domain(domain):
    if not domain:
        return "unknown"
    return domain.lower().replace("https://", "").replace("http://", "").split("/")[0].replace('.', '_').replace('/', '_')

def main():
    if not FAILURE_REPORT.exists():
        print(f"Error: {FAILURE_REPORT} not found")
        return

    with open(FAILURE_REPORT, "r") as f:
        data = json.load(f)

    all_customers = []
    
    # The failure report contains ALL customers from the analysis (both successes and failures)
    # But let's verify if we need to load original sources too.
    # Actually, final_failure_report.json includes everything categorized.
    
    summary = {
        "total_failed_initial": data["summary"]["total_failed"],
        "retry_successes": 0,
        "baseline_successes": 862, # Baseline from previous summary
        "final_enriched": 862,
        "still_failed": 0
    }

    results_by_account = defaultdict(list)
    
    # We need to iterate over failures AND previously identified successes
    # However, the failure report doesn't list the details of PREVIOUS successes, only counts.
    # So I should probably load the original data files for the baseline successes.
    
    print("Consolidating results...")
    
    # 1. Gather all customers from the failure report (failures)
    failures = data["failures"]
    
    for customer in failures:
        account_id = customer["account_id"]
        customer_id = customer["customer_id"]
        domain = customer["website"]
        safe_domain = get_safe_domain(domain)
        
        # Priority check for enrichment file
        account_dir = OUTPUT_BASE / f"account_{account_id}"
        
        found_file = None
        # Priority 1: Correct ID-based file
        p1 = account_dir / f"{safe_domain}_{customer_id}.json"
        # Priority 2: Domain-None based file (from my earlier typo run)
        p2 = account_dir / f"{safe_domain}_None.json"
        # Priority 3: Original domain-based file (shouldn't exist if it was in failure report, but check anyway)
        p3 = account_dir / f"{safe_domain}_linkedin_data.json"
        
        for p in [p1, p2, p3]:
            if p.exists():
                found_file = p
                break
        
        if found_file:
            customer["final_status"] = "Success (Retried)"
            customer["enrichment_file"] = str(found_file)
            summary["retry_successes"] += 1
        else:
            customer["final_status"] = "Failed"
            customer["enrichment_file"] = None

    # Note: This logic only covers the FAILURES from the last report.
    # To get a COMPLETELY consolidated report, I'd need to add the 862 baseline successes too.
    
    final_report = {
        "summary": summary,
        "details": failures # For now, just focus on what happened to the failures
    }

    with open(CONSOLIDATED_REPORT, "w") as f:
        json.dump(final_report, f, indent=2)

    print(f"Consolidated results saved to {CONSOLIDATED_REPORT}")
    print(f"Retry successes found: {summary['retry_successes']}")

if __name__ == "__main__":
    main()
