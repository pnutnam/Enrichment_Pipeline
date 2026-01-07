import json
import os
import csv
import re
from pathlib import Path
import shutil

def normalize_text(text):
    if not text or text == 'nan': return ""
    return str(text).lower().strip()

def normalize_domain_simple(text):
    if not text or text == 'nan': return ""
    text = normalize_text(text)
    for prefix in ["http://", "https://", "www."]:
        if text.startswith(prefix): text = text[len(prefix):]
    text = text.split("/")[0]
    return text.replace("_", ".")

def organize_files():
    base_dir = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
    enrichment_dir = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
    monumetric_dir = Path("/home/nate/.gemini/antigravity/scratch/monumetric_client")

    # 1. Build comprehensive account map
    id_to_account = {}
    website_to_account = {}
    name_to_account = {}

    # Load ALL account JSON files
    for json_data in enrichment_dir.glob("account_*_data*.json"):
        acc_match = re.search(r'account_(\d+)_data', json_data.name)
        if not acc_match: continue
        acc_id = acc_match.group(1)
        print(f"Loading {json_data.name} (Account {acc_id})...")
        try:
            with open(json_data, 'r') as f:
                records = json.load(f)
            
            # Handle different JSON structures
            if isinstance(records, dict):
                for key in ['customers', 'data', 'records']:
                    if key in records and isinstance(records[key], list):
                        records = records[key]
                        break
                else:
                    # Try to extract values if it's a dict of records
                    if records and any(isinstance(v, dict) and ('id' in v or 'customer_id' in v) for v in records.values()):
                        records = list(records.values())
            
            if isinstance(records, list):
                for rec in records:
                    if not isinstance(rec, dict): continue
                    cid = normalize_text(rec.get('id') or rec.get('customer_id'))
                    web = normalize_domain_simple(rec.get('website') or rec.get('resolved_website'))
                    name = normalize_text(rec.get('name') or rec.get('company'))
                    
                    if cid: id_to_account[cid] = acc_id
                    if web: website_to_account[web] = acc_id
                    if name: name_to_account[name] = acc_id
        except Exception as e:
            print(f"Error loading {json_data.name}: {e}")

    # Load from CSVs
    csv_files = [
        (enrichment_dir / "account_215_missing_linkedin.csv", "215"),
        (monumetric_dir / "account_215_missing_linkedin.csv", "215"),
        (monumetric_dir / "acct_219_final.csv", "219"),
        (monumetric_dir / "acct_219.csv", "219"),
        (enrichment_dir / "failed_linkedin_enrichment.csv", None)
    ]

    for csv_path, default_acc in csv_files:
        if not csv_path.exists(): continue
        print(f"Loading {csv_path.name}...")
        try:
            with open(csv_path, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    acc = normalize_text(row.get('account_id') or default_acc)
                    if not acc: continue
                    
                    cid = normalize_text(row.get('customer_id') or row.get('id'))
                    web = normalize_domain_simple(row.get('website') or row.get('original_website') or row.get('resolved_website'))
                    name = normalize_text(row.get('company') or row.get('name'))
                    
                    if cid: id_to_account[cid] = acc
                    if web: website_to_account[web] = acc
                    if name: name_to_account[name] = acc
        except Exception as e:
            print(f"Error loading {csv_path.name}: {e}")

    # 2. Process root files
    root_files = list(base_dir.glob("*.json"))
    print(f"\nProcessing {len(root_files)} root JSON files...")

    moved_count = 0
    skipped_count = 0

    for json_file in root_files:
        try:
            with open(json_file, 'r') as f:
                data = json.load(f)
            
            # Handle list format
            if isinstance(data, list):
                if data: data = data[0]
                else: data = {}
            
            # Extract metadata
            file_acc = normalize_text(data.get('account_id'))
            file_cid = normalize_text(data.get('customer_id') or data.get('id'))
            file_web = normalize_domain_simple(data.get('resolved_website') or data.get('website'))
            file_name = normalize_text(data.get('name'))

            # Extract ID from filename
            fn_id = ""
            id_match = re.search(r'id_(\d+)', json_file.name)
            if id_match: fn_id = id_match.group(1)
            
            fn_domain = normalize_domain_simple(json_file.name.replace("_linkedin_data.json", ""))

            # Resolve account
            target_acc = None
            
            # Priority 1: Explicit account_id
            if file_acc and file_acc != 'none':
                target_acc = file_acc
            
            # Priority 2: Customer ID
            if not target_acc:
                if file_cid in id_to_account: target_acc = id_to_account[file_cid]
                elif fn_id in id_to_account: target_acc = id_to_account[fn_id]
            
            # Priority 3: Website
            if not target_acc:
                if file_web in website_to_account: target_acc = website_to_account[file_web]
                elif fn_domain in website_to_account: target_acc = website_to_account[fn_domain]

            # Priority 4: Name
            if not target_acc:
                if file_name in name_to_account: target_acc = name_to_account[file_name]

            if target_acc:
                target_dir = base_dir / f"account_{target_acc}"
                target_dir.mkdir(exist_ok=True)
                shutil.move(str(json_file), str(target_dir / json_file.name))
                moved_count += 1
            else:
                skipped_count += 1
                
        except Exception as e:
            skipped_count += 1

    print(f"\n{'='*50}")
    print(f"FINAL RESULTS:")
    print(f"  ✓ Moved: {moved_count} files")
    print(f"  ⊗ Skipped: {skipped_count} files")
    print(f"{'='*50}")

if __name__ == "__main__":
    organize_files()
