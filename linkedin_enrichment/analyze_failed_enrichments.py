#!/usr/bin/env python3
"""
Analyze failed LinkedIn enrichments across all accounts
Identify which customers failed and categorize failure reasons
"""
import json
from pathlib import Path
from collections import defaultdict

ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
ACCOUNTS = [142, 165, 191, 172, 170, 164, 159, 153, 151]

def get_enriched_customer_ids(account_id):
    """Get set of customer IDs that have been enriched"""
    account_dir = OUTPUT_BASE / f"account_{account_id}"
    if not account_dir.exists():
        return set()
    
    enriched_ids = set()
    for json_file in account_dir.glob("*.json"):
        try:
            with open(json_file) as f:
                data = json.load(f)
                if 'customer_id' in data:
                    enriched_ids.add(data['customer_id'])
        except:
            pass
    
    return enriched_ids

def get_target_customers(account_id):
    """Get all customers that should have been enriched"""
    data_file = ENRICHMENT_DIR / f"account_{account_id}_data.json"
    if not data_file.exists():
        return []
    
    with open(data_file) as f:
        data = json.load(f)
    
    customers = data['details']
    targets = []
    
    for customer in customers:
        # Has website
        if customer.get('website') and customer['website'] not in ['N/A', '', None]:
            targets.append(customer)
        # Has valid email domain
        elif customer.get('email') and '@' in customer['email']:
            domain = customer['email'].split('@')[1]
            if domain not in ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']:
                targets.append(customer)
    
    return targets

def categorize_failure_reason(customer):
    """Categorize why a customer might have failed"""
    website = customer.get('website', '')
    email = customer.get('email', '')
    
    # No website, only email domain
    if not website or website in ['N/A', '', None]:
        if email:
            return 'email_domain_only'
        return 'no_data'
    
    # Check for problematic domains
    if any(x in website.lower() for x in ['linkedin.com', 'facebook.com', 'instagram.com', 'twitter.com']):
        return 'social_media_url'
    
    if any(x in website.lower() for x in ['google.com', 'zoom.us', 'shopify.com']):
        return 'service_platform_url'
    
    if any(x in website.lower() for x in ['skool.com', 'circle.so', 'toasttab.com']):
        return 'landing_page_url'
    
    # Has valid website
    return 'discovery_or_scraping_failed'

def main():
    print("="*80)
    print("ANALYZING FAILED LINKEDIN ENRICHMENTS")
    print("="*80)
    
    all_failures = defaultdict(list)
    failure_categories = defaultdict(int)
    
    total_targets = 0
    total_enriched = 0
    total_failed = 0
    
    for account_id in ACCOUNTS:
        print(f"\nAnalyzing Account {account_id}...")
        
        targets = get_target_customers(account_id)
        enriched_ids = get_enriched_customer_ids(account_id)
        
        target_ids = {c['id'] for c in targets}
        failed_ids = target_ids - enriched_ids
        
        total_targets += len(targets)
        total_enriched += len(enriched_ids)
        total_failed += len(failed_ids)
        
        print(f"  Targets: {len(targets)}")
        print(f"  Enriched: {len(enriched_ids)}")
        print(f"  Failed: {len(failed_ids)}")
        
        # Categorize failures
        for customer in targets:
            if customer['id'] in failed_ids:
                reason = categorize_failure_reason(customer)
                failure_categories[reason] += 1
                all_failures[account_id].append({
                    'customer_id': customer['id'],
                    'name': customer.get('name', 'N/A'),
                    'website': customer.get('website', 'N/A'),
                    'email': customer.get('email', 'N/A'),
                    'failure_reason': reason
                })
    
    # Save detailed failure report
    failure_report = {
        'summary': {
            'total_targets': total_targets,
            'total_enriched': total_enriched,
            'total_failed': total_failed,
            'success_rate': f"{(total_enriched/total_targets*100):.1f}%"
        },
        'failure_categories': dict(failure_categories),
        'failures_by_account': dict(all_failures)
    }
    
    output_file = ENRICHMENT_DIR / "failed_enrichments_analysis.json"
    with open(output_file, 'w') as f:
        json.dump(failure_report, f, indent=2)
    
    # Print summary
    print(f"\n{'='*80}")
    print("FAILURE ANALYSIS SUMMARY")
    print(f"{'='*80}")
    print(f"Total Targets: {total_targets}")
    print(f"Total Enriched: {total_enriched}")
    print(f"Total Failed: {total_failed}")
    print(f"Success Rate: {(total_enriched/total_targets*100):.1f}%")
    
    print(f"\n{'='*80}")
    print("FAILURE CATEGORIES")
    print(f"{'='*80}")
    for reason, count in sorted(failure_categories.items(), key=lambda x: x[1], reverse=True):
        pct = (count / total_failed * 100) if total_failed > 0 else 0
        print(f"{reason:<30} {count:>4} ({pct:>5.1f}%)")
    
    print(f"\n{'='*80}")
    print("FAILURES BY ACCOUNT")
    print(f"{'='*80}")
    for account_id in ACCOUNTS:
        failures = all_failures.get(account_id, [])
        if failures:
            print(f"\nAccount {account_id}: {len(failures)} failures")
            # Show top 5 failures
            for i, failure in enumerate(failures[:5], 1):
                print(f"  {i}. {failure['name']} (ID: {failure['customer_id']})")
                print(f"     Website: {failure['website']}")
                print(f"     Reason: {failure['failure_reason']}")
    
    print(f"\n{'='*80}")
    print(f"Detailed report saved to: {output_file}")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
