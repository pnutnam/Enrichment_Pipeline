import psycopg2
import json
import os
import argparse
import sys

# Connection string from monumetric_client
DB_URL = "postgresql://ueemr8ld2rv7jl:pbd758327b7bcfbf2eb04abaf31f6ef6fe52f44b274d267927767b0e0ea3b359b@ec2-34-201-142-49.compute-1.amazonaws.com:5432/dcqh91qqh57r0v"
DEFAULT_ACCOUNT_ID = 225
OUTPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "needs_linkedin.json")

def fetch_customers(account_id=DEFAULT_ACCOUNT_ID, limit=None):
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
      AND uc.website IS NOT NULL 
      AND uc.website <> ''
      AND uc.id NOT IN (
          SELECT ucpr.customer_id
          FROM "public"."user_customerplatformuserrelationship" ucpr
          JOIN "public"."user_platformuser" upu ON ucpr.platform_user_id = upu.id
          WHERE upu.platform = 'linkedin'
      )
    """
    if limit:
        query += f" LIMIT {int(limit)}"
    
    try:
        conn = psycopg2.connect(DB_URL)
        cur = conn.cursor()
        
        print(f"Executing query for Account ID {account_id}...")
        cur.execute(query, (account_id,))
        
        rows = cur.fetchall()
        print(f"Found {len(rows)} customers matching criteria.")
        
        customers = []
        for r in rows:
            customers.append({
                "id": r[0],
                "first_name": r[1],
                "last_name": r[2],
                "company": r[3],
                "website": r[4],
                "email": r[5],
                "status": "pending"
            })
            
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        
        # Merge with existing if file exists
        existing_data = []
        if os.path.exists(OUTPUT_FILE):
            with open(OUTPUT_FILE, "r") as f:
                try:
                    existing_data = json.load(f)
                except:
                    existing_data = []
        
        # Deduplicate by website/ID
        seen_ids = set(c["id"] for c in existing_data)
        new_count = 0
        for c in customers:
            if c["id"] not in seen_ids:
                existing_data.append(c)
                new_count += 1
        
        with open(OUTPUT_FILE, "w") as f:
            json.dump(existing_data, f, indent=4)
            
        print(f"Added {new_count} new customers. Total in queue: {len(existing_data)}")
        print(f"Saved to {OUTPUT_FILE}")
        
        conn.close()
        return existing_data
        
    except psycopg2.Error as e:
        print(f"DB Error: {e}")
        return []

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--account-id", type=int, default=DEFAULT_ACCOUNT_ID)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    
    if args.test:
        fetch_customers(account_id=args.account_id, limit=5)
    else:
        fetch_customers(account_id=args.account_id, limit=args.limit)
