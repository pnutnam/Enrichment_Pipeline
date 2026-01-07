import json
import subprocess
import os
import asyncio
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

# Configuration
ACCOUNTS = [151, 153, 159, 164, 165, 170, 172, 191]
BASE_INPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"
BASE_RESULTS_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"
HOLEHE_REPO_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"

# Residential Proxy Config
RESIDENTIAL_PROXY = "http://q17m6i5afhf8iao:eri4eebq4ccg52q@rp.scrapegw.com:6060"

def get_mx_provider(domain):
    # MX Check Logic
    try:
        result = subprocess.run(["dig", "MX", domain, "+short"], capture_output=True, text=True)
        mx_output = result.stdout.lower().strip()
        if not mx_output:
            return "not_set_up", "none"
        if "google" in mx_output:
            return "google", "google_workspace"
        if "outlook" in mx_output or "protection.outlook.com" in mx_output:
            return "office365", "microsoft_office_365"
        return "other", mx_output.split("\n")[0].split()[-1]
    except Exception as e:
        return "check_failed", "error"

def get_permutations_dict(full_name, domain):
    parts = full_name.lower().split()
    if len(parts) < 1: return {}
    
    first = "".join(c for c in parts[0] if c.isalnum())
    last = "".join(c for c in parts[-1] if c.isalnum()) if len(parts) > 1 else ""
    
    if not first: return {}
    f = first[0]
    l = last[0] if last else ""
    
    perms = {"first": f"{first}@{domain}"}
    if last:
        perms.update({
            "first.last": f"{first}.{last}@{domain}",
            "f_last": f"{first}_{last}@{domain}",
            "f.last": f"{f}.{last}@{domain}",
            "first_l": f"{first}{l}@{domain}",
            "firstlast": f"{first}{last}@{domain}",
        })
    return perms

def run_holehe(email, sites=None):
    env = os.environ.copy()
    env["HOLEHE_PROXY"] = RESIDENTIAL_PROXY
    cmd = ["./venv/bin/python3", "-c", "import holehe.core; holehe.core.main()", 
           "--no-color", "--no-clear", "--only-used", "--stop-on-first-hit"]
    if sites: cmd.extend(["--sites", sites])
    cmd.append(email)
    
    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=HOLEHE_REPO_DIR)
        found = []
        for line in result.stdout.splitlines():
            if line.startswith("[+]") and "Email used" not in line:
                found.append(line.replace("[+] ", "").strip())
        return found
    except: return []

def process_file_logic(file_path, overall_successful_formats):
    try:
        with open(file_path, "r") as f: data = json.load(f)
    except: return None
    
    # 1. Domain Logic
    domain_raw = data.get("resolved_website") or data.get("website", "")
    if not domain_raw: return None
    domain = domain_raw.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0].strip()
    if not domain or not data.get("employees"): return None
    
    # 2. MX & Parent Fallback
    provider_status, provider_name = get_mx_provider(domain)
    
    # Optimization: Fallback for subdomains
    if provider_status == "not_set_up" or (provider_status == "other" and domain.count('.') > 1):
        parts = domain.split('.')
        parent_domain = ".".join(parts[1:])
        p_status, p_name = get_mx_provider(parent_domain)
        
        if p_status in ["google", "office365"]:
            domain = parent_domain
            provider_status, provider_name = p_status, p_name
        elif provider_status == "not_set_up" and p_status != "not_set_up":
            domain = parent_domain
            provider_status, provider_name = p_status, p_name

    if provider_status == "not_set_up": return None # Skip invalid

    # 3. Verification Loop
    provider = provider_status if provider_status in ["google", "office365"] else None
    results = []
    
    employees = data.get("employees", [])
    for emp in employees:
        name = emp.get("name")
        if not name: continue
        
        perms_dict = get_permutations_dict(name, domain)
        if not perms_dict: continue
        
        # Sort keys
        prioritized = [k for k in overall_successful_formats if k in perms_dict]
        others = [k for k in perms_dict if k not in prioritized]
        
        hit = None
        for fmt in prioritized + others:
            email = perms_dict[fmt]
            found = []
            
            # Staged Probing
            if provider: found = run_holehe(email, provider)
            if not found: found = run_holehe(email, "amazon")
            if not found: found = run_holehe(email) # Full scan fallback
            
            if found:
                hit = {"name": name, "email": email, "sites": found, "format": fmt}
                if fmt in overall_successful_formats: overall_successful_formats.remove(fmt)
                overall_successful_formats.insert(0, fmt)
                break
        
        if hit: results.append(hit)

    if not results: return None
    
    return {
        "company": data.get("name"),
        "domain": domain,
        "mx_provider": provider_name,
        "verified_emails": results
    }

def process_account(account_id):
    print(f"[{account_id}] Starting processing...")
    input_dir = Path(BASE_INPUT_DIR) / f"account_{account_id}"
    results_dir = Path(BASE_RESULTS_DIR) / f"results_{account_id}"
    os.makedirs(results_dir, exist_ok=True)
    
    if not input_dir.exists():
        print(f"[{account_id}] Input dir not found: {input_dir}")
        return
        
    files = list(input_dir.glob("*.json"))
    print(f"[{account_id}] Found {len(files)} files.")
    
    overall_formats = ["first", "first.last", "f.last"]
    processed_count = 0
    
    for f in files:
        out_file = results_dir / f"verified_{f.name}"
        if out_file.exists(): 
            try:
                with open(out_file) as j: 
                    res = json.load(j)
                    # Learn formats from cached results too
                    for v in res.get("verified_emails", []):
                        if v.get("format") not in overall_formats: overall_formats.insert(0, v.get("format"))
            except: pass
            continue
            
        res = process_file_logic(f, overall_formats)
        if res:
            with open(out_file, "w") as j: 
                json.dump(res, j, indent=2)
        processed_count += 1
        
    print(f"[{account_id}] Completed. Processed {processed_count} new files.")
    
    # Generate Account Summary
    all_res = []
    for r in results_dir.glob("verified_*.json"):
        try:
             with open(r) as j: all_res.append(json.load(j))
        except: pass
        
    with open(results_dir / f"final_report_{account_id}.json", "w") as rf:
        json.dump(all_res, rf, indent=2)

def main():
    print(f"Starting SEQUENTIAL verification for accounts: {ACCOUNTS}")
    print("Processing one account at a time to maximize proxy throughput...")
    
    for acc in ACCOUNTS:
        try:
            process_account(acc)
            print(f"✓ Account {acc} finished successfully.\n")
        except Exception as e:
            print(f"✗ Account {acc} failed with error: {e}\n")

if __name__ == "__main__":
    main()
