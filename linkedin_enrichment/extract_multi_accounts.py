#!/usr/bin/env python3
"""
Extract complete customer data for multiple accounts from PostgreSQL.
Includes ALL fields: email, Instagram, website, LinkedIn, etc.
Based on db_client.py but enhanced to capture social platform data.
"""
import psycopg2
import json
import os
from pathlib import Path

# Database connection
DB_URL = "postgresql://ueemr8ld2rv7jl:pbd758327b7bcfbf2eb04abaf31f6ef6fe52f44b274d267927767b0e0ea3b359b@ec2-34-201-142-49.compute-1.amazonaws.com:5432/dcqh91qqh57r0v"

# Accounts to process
ACCOUNTS = [191, 172, 170, 164, 159, 153, 151, 142]

# Output directory
OUTPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")

def fetch_account_data(account_id):
    """
    Fetch all customer data for an account including social platforms.
    Returns data in the same format as account_165_data.json
    """
    
    # Main query to get customer base info
    query = """
    SELECT 
        uc.id,
        uc.first_name,
        uc.last_name,
        uc.company,
        uc.website,
        uc.email
    FROM "public"."user_accountcustomerrelationship" uacr
    JOIN "public"."user_customer" uc ON uacr.customer_id = uc.id
    WHERE uacr.account_id = %s
    ORDER BY uc.id
    """
    
    # Query to get platform user data (Instagram, LinkedIn, etc.)
    platform_query = """
    SELECT 
        ucpr.customer_id,
        upu.platform,
        upu.username
    FROM "public"."user_customerplatformuserrelationship" ucpr
    JOIN "public"."user_platformuser" upu ON ucpr.platform_user_id = upu.id
    WHERE ucpr.customer_id = ANY(%s)
    """
    
    try:
        conn = psycopg2.connect(DB_URL)
        cur = conn.cursor()
        
        print(f"\n{'='*80}")
        print(f"Extracting data for Account {account_id}")
        print(f"{'='*80}")
        
        # Get customers
        cur.execute(query, (account_id,))
        rows = cur.fetchall()
        print(f"Found {len(rows)} customers")
        
        if not rows:
            print(f"No customers found for account {account_id}")
            conn.close()
            return None
        
        # Build customer dict
        customers = {}
        customer_ids = []
        for r in rows:
            customer_id = r[0]
            customer_ids.append(customer_id)
            
            # Combine first_name + last_name or use company
            name = None
            if r[1] and r[2]:
                name = f"{r[1]} {r[2]}".strip()
            elif r[1]:
                name = r[1]
            elif r[2]:
                name = r[2]
            elif r[3]:
                name = r[3]
            
            customers[customer_id] = {
                "id": customer_id,
                "name": name,
                "website": r[4],
                "email": r[5],
                "instagram": None,
                "linkedin": None
            }
        
        # Get platform data - ALL platforms for each customer
        cur.execute(platform_query, (customer_ids,))
        platform_rows = cur.fetchall()
        print(f"Found {len(platform_rows)} platform relationships")
        
        # Track all unique platforms we find
        all_platforms = set()
        
        for pr in platform_rows:
            customer_id, platform, username = pr
            if customer_id in customers:
                all_platforms.add(platform)
                
                # Store platform data dynamically
                if platform == 'instagram':
                    # Username is already clean for Instagram
                    if username:
                        customers[customer_id]['instagram'] = username
                elif platform == 'linkedin':
                    # For LinkedIn, username might be a URL or handle
                    customers[customer_id]['linkedin'] = username
                else:
                    # Store other platforms dynamically (facebook, twitter, etc.)
                    customers[customer_id][platform] = username
        
        # Filter out None platforms before printing
        all_platforms = {p for p in all_platforms if p is not None}
        print(f"Platforms found: {', '.join(sorted(all_platforms))}")
        
        # Convert to list and create summary
        details = list(customers.values())
        
        # Calculate statistics for all platforms
        stats = {
            "total": len(details),
            "with_website": sum(1 for c in details if c.get('website')),
            "with_email": sum(1 for c in details if c.get('email'))
        }
        
        # Add stats for each platform found
        for platform in all_platforms:
            stats[f"with_{platform}"] = sum(1 for c in details if c.get(platform))
        
        result = {**stats, "details": details}
        
        # Save to file
        output_file = OUTPUT_DIR / f"account_{account_id}_data.json"
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2)
        
        print(f"\nSummary for Account {account_id}:")
        print(f"  Total customers: {stats['total']}")
        print(f"  With website: {stats['with_website']}")
        print(f"  With email: {stats['with_email']}")
        for platform in sorted(all_platforms):
            print(f"  With {platform}: {stats[f'with_{platform}']}")
        print(f"\nSaved to: {output_file}")
        
        conn.close()
        return result
        
    except psycopg2.Error as e:
        print(f"DB Error for account {account_id}: {e}")
        return None

def main():
    print("Multi-Account Data Extraction")
    print("="*80)
    
    all_results = {}
    
    for account_id in ACCOUNTS:
        result = fetch_account_data(account_id)
        if result:
            # Store summary (excluding details array)
            summary = {k: v for k, v in result.items() if k != 'details'}
            all_results[account_id] = summary
    
    # Print summary table
    print(f"\n{'='*80}")
    print("SUMMARY OF ALL ACCOUNTS")
    print(f"{'='*80}")
    print(f"{'Account':<10} | {'Total':<8} | {'Website':<10} | {'Email':<8} | {'Instagram':<12} | {'LinkedIn':<10}")
    print("-"*80)
    
    for account_id in ACCOUNTS:
        if account_id in all_results:
            r = all_results[account_id]
            print(f"{account_id:<10} | {r['total']:<8} | {r.get('with_website', 0):<10} | {r.get('with_email', 0):<8} | {r.get('with_instagram', 0):<12} | {r.get('with_linkedin', 0):<10}")
    
    print("="*80)
    
    # Save summary
    summary_file = OUTPUT_DIR / "account_extraction_summary.json"
    with open(summary_file, 'w') as f:
        json.dump(all_results, f, indent=2)
    print(f"\nSummary saved to: {summary_file}")

if __name__ == "__main__":
    main()
