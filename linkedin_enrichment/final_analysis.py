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
    
    customer_start_pattern = re.compile(r"INFO:batch_client:--- \[\d+/\d+\] (.*) \(ID: (\d+)\) ---")
    
    for log_file in LOG_FILES:
        with open(log_file, "r") as f:
            for line in f:
                match = customer_start_pattern.search(line)
                if match:
                    current_customer_id = int(match.group(2))
                    continue
                
                if current_customer_id:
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
    category_stats = defaultdict(int)
    
    for account_id, failures in failed_data["failures_by_account"].items():
        for failure in failures:
            cid = failure["customer_id"]
            errors = log_errors.get(cid, [])
            
            # Categories:
            # 1. Technical: API/Key limits
            # 2. Technical: Scraper/Driver errors
            # 3. Data: Discovery returned no results
            # 4. Data: Email domain only (and no discovery result)
            
            has_api_limit = any("Quota Exceeded" in e or "Search API Error" in e or "expired" in e.lower() for e in errors)
            has_driver_error = any("Unable to obtain driver" in e or "Message: driver_location" in e for e in errors)
            has_proxy_error = any("Proxy Authentication" in e or "407" in e for e in errors)
            has_no_linkedin = any("No LinkedIn URL found" in e for e in errors)
            has_no_data_returned = any("No data returned from scraper" in e for e in errors)
            
            # Determine Final Category
            if has_api_limit:
                category = "Technical: API Key Limit/Error"
            elif has_driver_error:
                category = "Technical: Driver Initialization Error"
            elif has_proxy_error:
                category = "Technical: Proxy Error"
            elif has_no_data_returned:
                category = "Scraping: Blocked/Empty Content"
            elif has_no_linkedin:
                category = "Data: Discovery (No results found)"
            else:
                # Default to base reason if no specific log error matched
                if failure["failure_reason"] == "email_domain_only":
                    category = "Data: Email Domain Only (Discovery attempted)"
                else:
                    category = "Discovery Failure (No specific log error)"

            category_stats[category] += 1
            
            detailed_report.append({
                "account_id": account_id,
                "customer_id": cid,
                "name": failure["name"],
                "website": failure["website"],
                "email": failure["email"],
                "final_category": category,
                "log_errors": errors
            })
            
    output = {
        "summary": {
            "total_failed": len(detailed_report),
            "categories": dict(category_stats)
        },
        "failures": detailed_report
    }
    
    with open(ENRICHMENT_DIR / "final_failure_report.json", "w") as f:
        json.dump(output, f, indent=2)
        
    print("Final failure analysis complete.")
    print("\nFailure Categories:")
    for cat, count in sorted(category_stats.items(), key=lambda x: x[1], reverse=True):
        print(f" - {cat}: {count}")

if __name__ == "__main__":
    main()
