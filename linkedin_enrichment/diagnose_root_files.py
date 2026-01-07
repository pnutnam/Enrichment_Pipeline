import json
import os
import csv
import re
from pathlib import Path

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

def diagnostic():
    base_dir = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
    enrichment_dir = Path("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
    monumetric_dir = Path("/home/nate/.gemini/antigravity/scratch/monumetric_client")

    # 1. Build master index
    index = {} # (type, value) -> list of accounts

    def add_to_index(t, v, acc):
        if not v: return
        key = (t, v)
        if key not in index: index[key] = set()
        index[key].add(acc)

    # Load from Account JSONs
    for json_data in enrichment_dir.glob("account_*_data.json"):
        acc_match = re.search(r'account_(\d+)_data', json_data.name)
        if not acc_match: continue
        acc_id = acc_match.group(1)
        try:
            with open(json_data, 'r') as f:
                records = json.load(f)
            if isinstance(records, dict):
                for k in ['customers', 'data', 'records']:
                    if k in records and isinstance(records[k], list):
                        records = records[k]
                        break
                else: records = list(records.values())
            
            if isinstance(records, list):
                for rec in records:
                    if not isinstance(rec, dict): continue
                    add_to_index('id', normalize_text(rec.get('id') or rec.get('customer_id')), acc_id)
                    add_to_index('web', normalize_domain_simple(rec.get('website') or rec.get('resolved_website')), acc_id)
                    add_to_index('name', normalize_text(rec.get('name') or rec.get('company')), acc_id)
        except: pass

    # Load from CSVs
    csv_configs = [
        (enrichment_dir / "account_215_missing_linkedin.csv", "215"),
        (monumetric_dir / "acct_219_final.csv", "219"),
        (enrichment_dir / "failed_linkedin_enrichment.csv", None)
    ]
    for csv_path, default_acc in csv_configs:
        if not csv_path.exists(): continue
        try:
            with open(csv_path, 'r', encoding='utf-8', errors='ignore') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    acc = normalize_text(row.get('account_id') or default_acc)
                    if not acc: continue
                    add_to_index('id', normalize_text(row.get('customer_id') or row.get('id')), acc)
                    add_to_index('web', normalize_domain_simple(row.get('website') or row.get('original_website')), acc)
                    add_to_index('name', normalize_text(row.get('company') or row.get('name')), acc)
        except: pass

    # 2. Check root files
    root_files = list(base_dir.glob("*.json"))
    results = []

    for f in root_files:
        try:
            with open(f, 'r') as jf:
                data = json.load(jf)
            
            # Handle potential list
            if isinstance(data, list):
                if data: data = data[0]
                else: data = {}
            
            cid = normalize_text(data.get('customer_id') or data.get('id'))
            web = normalize_domain_simple(data.get('resolved_website') or data.get('website'))
            name = normalize_text(data.get('name'))
            
            potential_accs = set()
            if ('id', cid) in index: potential_accs.update(index[('id', cid)])
            if ('web', web) in index: potential_accs.update(index[('web', web)])
            if ('name', name) in index: potential_accs.update(index[('name', name)])
            
            results.append({
                'file': f.name,
                'id': cid,
                'web': web,
                'name': name,
                'found_accs': list(potential_accs)
            })
        except: pass

    # Print first 20 results for inspection
    print(f"Total files checked: {len(results)}")
    print("-" * 40)
    for r in results[:20]:
        print(f"File: {r['file']}")
        print(f"  IDs: {r['id']} | Web: {r['web']} | Name: {r['name']}")
        print(f"  Found Accs: {r['found_accs']}")
    
    # Summary of counts
    acc_counts = {}
    for r in results:
        for a in r['found_accs']:
            acc_counts[a] = acc_counts.get(a, 0) + 1
    print("-" * 40)
    print("Account distribution of root files:")
    for a, c in sorted(acc_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"Account {a}: {c} files")
    
    unresolved = [r for r in results if not r['found_accs']]
    print(f"Unresolved: {len(unresolved)} files")

if __name__ == "__main__":
    diagnostic()
