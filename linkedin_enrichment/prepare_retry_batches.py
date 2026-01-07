#!/usr/bin/env python3
import json
from pathlib import Path
from collections import defaultdict

FAILURE_REPORT = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/final_failure_report.json")
OUTPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/retry_batches")

def main():
    if not FAILURE_REPORT.exists():
        print(f"Error: {FAILURE_REPORT} not found")
        return

    OUTPUT_DIR.mkdir(exist_ok=True)

    with open(FAILURE_REPORT, "r") as f:
        data = json.load(f)

    # Filter for retryable categories
    retryable_categories = [
        "Technical: API Key Limit/Error",
        "Technical: Driver Initialization Error",
        "Technical: Proxy Error",
        "Scraping: Blocked/Empty Content"
    ]

    retry_by_account = defaultdict(list)
    
    for failure in data["failures"]:
        if failure["final_category"] in retryable_categories:
            account_id = failure["account_id"]
            # Reconstruct target structure for scraper
            # Map website from website or email domain logic if website is null
            website = failure["website"]
            if not website and failure["email"]:
                from service_domain_filter import is_service_domain
                emails = failure["email"].split(",")
                for email in emails:
                    domain = email.strip().split("@")[-1]
                    if not is_service_domain(domain):
                        website = domain
                        break
            
            retry_by_account[account_id].append({
                "id": failure["customer_id"],
                "account_id": int(account_id),
                "name": failure["name"],
                "website": website,
                "email": failure["email"]
            })

    summary = {}
    for account_id, targets in retry_by_account.items():
        output_file = OUTPUT_DIR / f"account_{account_id}_retry.json"
        with open(output_file, "w") as f:
            json.dump(targets, f, indent=2)
        summary[account_id] = len(targets)
        print(f"Created {output_file} with {len(targets)} targets.")

    print("\nRetry Summary:")
    for acc, count in summary.items():
        print(f" - Account {acc}: {count}")
    print(f"Total retry targets: {sum(summary.values())}")

if __name__ == "__main__":
    main()
