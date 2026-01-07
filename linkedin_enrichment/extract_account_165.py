#!/usr/bin/env python3
"""
Extract Account 165 data from PostgreSQL for comparison.
"""
import psycopg2
import json
from pathlib import Path

# Database connection
DB_URL = "postgresql://ueemr8ld2rv7jl:pbd758327b7bcfbf2eb04abaf31f6ef6fe52f44b274d267927767b0e0ea3b359b@ec2-34-201-142-49.compute-1.amazonaws.com:5432/dcqh91qqh57r0v"

# Output directory
OUTPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")

def fetch_account_165():
    """Fetch all customer data for Account 165"""
    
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
    WHERE uacr.account_id = 165
    ORDER BY uc.id
    """
    
    # Query to get platform user data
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
        
        print("Extracting Account 165 data from database...")
        
        # Get customers
        cur.execute(query)
        rows = cur.fetchall()
        print(f"Found {len(rows)} customers")
        
        if not rows:
            print("No customers found")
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
        
        # Get platform data
        cur.execute(platform_query, (customer_ids,))
        platform_rows = cur.fetchall()
        print(f"Found {len(platform_rows)} platform relationships")
        
        all_platforms = set()
        
        for pr in platform_rows:
            customer_id, platform, username = pr
            if customer_id in customers:
                all_platforms.add(platform)
                
                if platform == 'instagram':
                    if username:
                        customers[customer_id]['instagram'] = username
                elif platform == 'linkedin':
                    customers[customer_id]['linkedin'] = username
                else:
                    customers[customer_id][platform] = username
        
        all_platforms = {p for p in all_platforms if p is not None}
        details = list(customers.values())
        
        # Calculate statistics
        stats = {
            "total": len(details),
            "with_website": sum(1 for c in details if c.get('website')),
            "with_email": sum(1 for c in details if c.get('email'))
        }
        
        for platform in all_platforms:
            stats[f"with_{platform}"] = sum(1 for c in details if c.get(platform))
        
        result = {**stats, "details": details}
        
        # Save to file
        output_file = OUTPUT_DIR / "account_165_data_new.json"
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2)
        
        print(f"\nSaved to: {output_file}")
        print(f"Total: {stats['total']}, Website: {stats['with_website']}, Email: {stats['with_email']}")
        
        conn.close()
        return result
        
    except Exception as e:
        print(f"Error: {e}")
        return None

if __name__ == "__main__":
    fetch_account_165()
