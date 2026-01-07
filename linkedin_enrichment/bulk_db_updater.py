import requests
import json
from pathlib import Path

# Configuration
JSON_DIR = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
BASE_URL = "https://maker-services.monumetric.com/customer/"
HEADERS = {'Authorization': 'Token 4b7f2e793f5c4470424cbd141e45f8244d602a0a4e0c0fadda233e9bfd041ce5'}

import sys
FILTER_NAME = sys.argv[1].lower() if len(sys.argv) > 1 else None

def patch_customer(customer_id, account_id, dry_run=True, **kwargs):
    """
    Generalized patch function for Monumetric Customer API.
    
    Supported Fields (from Schema):
    customer_type, audiences, ig_username, locked_fields, linkedin_profile,
    x_username, youtube_username, facebook_username, pinterest_username,
    tiktok_username, first_name, last_name, email, role, company, website,
    metadata, status
    """
    url = f"{BASE_URL}{customer_id}/"
    params = {'account': int(account_id)}
    payload = kwargs
    
    if dry_run:
        print(f"\n[DRY RUN] Would patch CID: {customer_id} (Account: {account_id})")
        print(f"Payload: {json.dumps(payload, indent=4)}")
        return 200, {"status": "dry_run"}
    
    try:
        r = requests.patch(url=url, params=params, json=payload, headers=HEADERS)
        print(f"[{customer_id}] Status: {r.status_code}")
        return r.status_code, r.json()
    except Exception as e:
        print(f"[{customer_id}] Error: {e}")
        return 500, str(e)

def get_mapping_data():
    """
    Reads the enriched JSON files and pulls identifying IDs and contact data.
    """
    if not JSON_DIR.exists():
        print(f"Error: Directory {JSON_DIR} not found.")
        return []

    found_records = []
    
    # Process all *_linkedin_data.json files in the directory
    for json_path in JSON_DIR.glob("*_linkedin_data.json"):
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            customer_id = data.get('customer_id')
            account_id = data.get('account_id')
            
            # Skip if missing identifiers in JSON
            if not customer_id or not account_id:
                # print(f"Skipping {json_path.name}: Missing customer_id or account_id")
                continue
            
            # Find the first employee with a verified email
            employees = data.get("employees", [])
            target_emp = None
            for emp in employees:
                if emp.get("name") and emp.get("verified_email"):
                    target_emp = emp
                    break
            
            # Payload mapping
            payload = {
                "company": data.get("name"), 
                "website": data.get("website"),
                "linkedin_profile": data.get("url"), # The company LinkedIn page
            }
            
            # If we found an employee with a verified email, include it
            if target_emp:
                name = target_emp.get("name", "")
                name_parts = name.split()
                payload["first_name"] = name_parts[0] if name_parts else ""
                payload["last_name"] = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""
                payload["email"] = target_emp.get("verified_email")
                payload["role"] = target_emp.get("title") or target_emp.get("headline")

            record = {
                "customer_id": int(customer_id),
                "account_id": int(account_id),
                "source_file": json_path.name,
                "payload": {k: v for k, v in payload.items() if v is not None}
            }
            found_records.append(record)
        except Exception as e:
            print(f"Error processing {json_path.name}: {e}")
                
    return found_records

def main():
    records = get_mapping_data()
    if FILTER_NAME:
        records = [r for r in records if (r["payload"].get("company") and FILTER_NAME in r["payload"]["company"].lower()) or 
                                         (r["payload"].get("website") and FILTER_NAME in r["payload"]["website"].lower())]
    
    print(f"Found {len(records)} records ready for mapping scrutiny.")
    
    # ALWAYS set dry_run=True unless explicitly ready to push changes
    # The user requested 'Don't patch or post anything just update py doc to reflects this mapping and functionality'
    for rec in records:
        print(f"\n--- Mapping for {rec['source_file']} ---")
        patch_customer(rec["customer_id"], rec["account_id"], dry_run=True, **rec["payload"])

if __name__ == "__main__":
    main()
