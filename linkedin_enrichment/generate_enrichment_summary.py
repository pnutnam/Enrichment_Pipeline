#!/usr/bin/env python3
"""
Generate comprehensive enrichment summary by account
Shows websites discovered, LinkedIn connections, and employee data
"""
import json
from pathlib import Path
from collections import defaultdict

ENRICHMENT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
OUTPUT_BASE = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
ACCOUNTS = [142, 165, 191, 172, 170, 164, 159, 153, 151]

def analyze_account(account_id):
    """Analyze enrichment results for one account"""
    account_dir = OUTPUT_BASE / f"account_{account_id}"
    if not account_dir.exists():
        return None
    
    json_files = list(account_dir.glob("*.json"))
    
    stats = {
        'account_id': account_id,
        'total_enriched': len(json_files),
        'with_linkedin_url': 0,
        'with_employees': 0,
        'total_employees': 0,
        'with_company_data': 0,
        'avg_employees': 0,
        'companies_by_size': defaultdict(int)
    }
    
    for json_file in json_files:
        try:
            with open(json_file) as f:
                data = json.load(f)
            
            # Check for LinkedIn URL
            if data.get('linkedin_url'):
                stats['with_linkedin_url'] += 1
            
            # Check for employees
            employees = data.get('employees', [])
            if employees:
                stats['with_employees'] += 1
                stats['total_employees'] += len(employees)
            
            # Check for company data
            if data.get('name') or data.get('about') or data.get('company_size'):
                stats['with_company_data'] += 1
            
            # Categorize by company size
            company_size = data.get('company_size', 'Unknown')
            stats['companies_by_size'][company_size] += 1
            
        except Exception as e:
            continue
    
    if stats['with_employees'] > 0:
        stats['avg_employees'] = stats['total_employees'] / stats['with_employees']
    
    return stats

def main():
    print("="*80)
    print("LINKEDIN ENRICHMENT RESULTS SUMMARY BY ACCOUNT")
    print("="*80)
    
    all_stats = []
    total_enriched = 0
    total_linkedin = 0
    total_employees_found = 0
    total_employee_count = 0
    
    for account_id in ACCOUNTS:
        stats = analyze_account(account_id)
        if stats:
            all_stats.append(stats)
            total_enriched += stats['total_enriched']
            total_linkedin += stats['with_linkedin_url']
            total_employees_found += stats['with_employees']
            total_employee_count += stats['total_employees']
    
    # Print detailed results
    print(f"\n{'Account':<10} {'Enriched':<12} {'LinkedIn':<12} {'Employees':<12} {'Avg Emp':<10}")
    print("-"*80)
    
    for stats in all_stats:
        account_id = stats['account_id']
        enriched = stats['total_enriched']
        linkedin = stats['with_linkedin_url']
        emp_companies = stats['with_employees']
        avg_emp = stats['avg_employees']
        
        linkedin_pct = (linkedin/enriched*100) if enriched > 0 else 0
        emp_pct = (emp_companies/enriched*100) if enriched > 0 else 0
        
        print(f"{account_id:<10} {enriched:<12} {linkedin:<4} ({linkedin_pct:>5.1f}%) {emp_companies:<4} ({emp_pct:>5.1f}%) {avg_emp:>6.1f}")
    
    print("-"*80)
    overall_linkedin_pct = (total_linkedin/total_enriched*100) if total_enriched > 0 else 0
    overall_emp_pct = (total_employees_found/total_enriched*100) if total_enriched > 0 else 0
    overall_avg_emp = (total_employee_count/total_employees_found) if total_employees_found > 0 else 0
    
    print(f"{'TOTAL':<10} {total_enriched:<12} {total_linkedin:<4} ({overall_linkedin_pct:>5.1f}%) {total_employees_found:<4} ({overall_emp_pct:>5.1f}%) {overall_avg_emp:>6.1f}")
    
    # Detailed breakdown
    print(f"\n{'='*80}")
    print("DETAILED BREAKDOWN BY ACCOUNT")
    print(f"{'='*80}")
    
    for stats in all_stats:
        print(f"\n--- Account {stats['account_id']} ---")
        print(f"Total Customers Enriched: {stats['total_enriched']}")
        print(f"LinkedIn URLs Found: {stats['with_linkedin_url']} ({stats['with_linkedin_url']/stats['total_enriched']*100:.1f}%)")
        print(f"Companies with Employees: {stats['with_employees']} ({stats['with_employees']/stats['total_enriched']*100:.1f}%)")
        print(f"Total Employees Discovered: {stats['total_employees']}")
        print(f"Average Employees per Company: {stats['avg_employees']:.1f}")
        print(f"Companies with Full Data: {stats['with_company_data']} ({stats['with_company_data']/stats['total_enriched']*100:.1f}%)")
        
        # Company size distribution
        if stats['companies_by_size']:
            print(f"\nCompany Size Distribution:")
            for size, count in sorted(stats['companies_by_size'].items(), key=lambda x: x[1], reverse=True)[:5]:
                print(f"  {size}: {count}")
    
    # Save summary
    summary = {
        'overall': {
            'total_enriched': total_enriched,
            'total_linkedin_urls': total_linkedin,
            'total_companies_with_employees': total_employees_found,
            'total_employees_discovered': total_employee_count,
            'avg_employees_per_company': overall_avg_emp,
            'linkedin_url_rate': f"{overall_linkedin_pct:.1f}%",
            'employee_data_rate': f"{overall_emp_pct:.1f}%"
        },
        'by_account': {str(s['account_id']): s for s in all_stats}
    }
    
    output_file = ENRICHMENT_DIR / "enrichment_results_summary.json"
    with open(output_file, 'w') as f:
        json.dump(summary, f, indent=2)
    
    print(f"\n{'='*80}")
    print(f"Summary saved to: {output_file}")
    print(f"{'='*80}")

if __name__ == "__main__":
    main()
