#!/usr/bin/env python3
import json
import re
from pathlib import Path
from collections import defaultdict

ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
LOG_FILES = list(ENRICHMENT_DIR.glob("enrichment_*_auto.log")) + list(ENRICHMENT_DIR.glob("enrichment_*_new.log"))
FAILURE_JSON = ENRICHMENT_DIR / "failed_enrichments_analysis.json"

def parse_logs():
    customer_errors = defaultdict(list)
    current_customer_id = None
    
    # Pattern to match: INFO:batch_client:--- [1/18] lostburroaz.com (ID: 4704) ---
    customer_start_pattern = re.compile(r"INFO:batch_client:--- \[\d+/\d+\] (.*) \(ID: (\d+)\) ---")
    
    for log_file in LOG_FILES:
        with open(log_file, "r") as f:
            for line in f:
                match = customer_start_pattern.search(line)
                if match:
                    current_customer_id = int(match.group(2))
                    continue
                
                if current_customer_id:
                    # Capture errors/warnings for this customer
                    if "ERROR" in line or "WARNING" in line:
                        error_msg = line.split(":", 2)[-1].strip()
                        if error_msg not in customer_errors[current_customer_id]:
                            customer_errors[current_customer_id].append(error_msg)
                            
    return customer_errors

def main():
    if not FAILURE_JSON.exists():
        print(f"Error: {FAILURE_JSON} not found")
        return

    with open(FAILURE_JSON, "r") as f:
        failed_data = json.load(f)
        
    log_errors = parse_logs()
    
    detailed_report = []
    
    for account_id, failures in failed_data["failures_by_account"].items():
        for failure in failures:
            cid = failure["customer_id"]
            errors = log_errors.get(cid, [])
            
            # Refine reason based on log errors
            refined_reason = failure["failure_reason"]
            if refined_reason == "discovery_or_scraping_failed":
                if any("No LinkedIn URL found" in e for e in errors):
                    refined_reason = "discovery_failed (search returned no results)"
                elif any("Unable to obtain driver for chrome" in e for e in errors):
                    refined_reason = "scraping_failed (driver error)"
                elif any("Proxy Authentication Required" in e for e in errors):
                    refined_reason = "scraping_failed (proxy error)"
                elif any("No data returned from scraper" in e for e in errors):
                    refined_reason = "scraping_failed (empty data/blocked)"
                elif any("Quota Exceeded" in e for e in errors) or any("Search API Error" in e for e in errors):
                    refined_reason = "discovery_failed (API limit/error)"
            
            detailed_report.append({
                "account_id": account_id,
                "customer_id": cid,
                "name": failure["name"],
                "website": failure["website"],
                "email": failure["email"],
                "base_reason": failure["failure_reason"],
                "refined_reason": refined_reason,
                "log_errors": errors
            })
            
    # Statistics on refined reasons
    refined_stats = defaultdict(int)
    for entry in detailed_report:
        refined_stats[entry["refined_reason"]] += 1
        
    output = {
        "summary": failed_data["summary"],
        "refined_failure_categories": dict(refined_stats),
        "detailed_failures": detailed_report
    }
    
    with open(ENRICHMENT_DIR / "granular_failure_analysis.json", "w") as f:
        json.dump(output, f, indent=2)
        
    print("Granular failure analysis complete.")
    print("\nRefined Categories:")
    for reason, count in sorted(refined_stats.items(), key=lambda x: x[1], reverse=True):
        print(f" - {reason}: {count}")

if __name__ == "__main__":
    main()
