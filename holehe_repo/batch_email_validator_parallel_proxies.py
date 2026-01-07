import json
import subprocess
import os
import requests
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import Manager

# Configuration
ACCOUNTS = [151, 153, 159, 164, 165, 170, 172, 191]
BASE_INPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"
BASE_RESULTS_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"
HOLEHE_REPO_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"
PROXY_FILE = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/proxyscrape_premium_http_proxies.txt"

def load_proxies():
    """Load all proxies from file"""
    with open(PROXY_FILE, "r") as f:
        return [line.strip() for line in f if line.strip()]

def validate_proxy(proxy):
    """Test if proxy is working by making a simple request"""
    proxy_url = f"http://{proxy}"
    proxies = {"http": proxy_url, "https": proxy_url}
    try:
        resp = requests.get("http://httpbin.org/ip", proxies=proxies, timeout=10)
        if resp.status_code == 200:
            return True
    except:
        pass
    return False

def reserve_proxy(proxy_pool, reserved_proxies):
    """Reserve and validate a working proxy from the pool"""
    for proxy in proxy_pool:
        if proxy not in reserved_proxies:
            print(f"  Testing proxy: {proxy[:30]}...")
            if validate_proxy(proxy):
                reserved_proxies.append(proxy)
                print(f"  ✓ Proxy validated and reserved")
                return proxy
            else:
                print(f"  ✗ Proxy failed validation")
    return None

def get_mx_provider(domain):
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
    except:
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

def run_holehe(email, sites, proxy):
    """Run holehe with specific proxy"""
    env = os.environ.copy()
    env["HOLEHE_PROXY"] = f"http://{proxy}"
    
    cmd = ["./venv/bin/python3", "-c", "import holehe.core; holehe.core.main()", 
           "--no-color", "--no-clear", "--only-used", "--stop-on-first-hit"]
    if sites: 
        cmd.extend(["--sites", sites])
    cmd.append(email)
    
    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=HOLEHE_REPO_DIR)
        found = []
        for line in result.stdout.splitlines():
            if line.startswith("[+]") and "Email used" not in line:
                found.append(line.replace("[+] ", "").strip())
        return found
    except:
        return []

def process_file_logic(file_path, overall_successful_formats, proxy):
    try:
        with open(file_path, "r") as f: 
            data = json.load(f)
    except: 
        return None
    
    domain_raw = data.get("resolved_website") or data.get("website", "")
    if not domain_raw: return None
    domain = domain_raw.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0].strip()
    if not domain or not data.get("employees"): return None
    
    provider_status, provider_name = get_mx_provider(domain)
    
    # Parent domain fallback
    if provider_status == "not_set_up" or (provider_status == "other" and domain.count('.') > 1):
        parts = domain.split('.')
        parent_domain = ".".join(parts[1:])
        p_status, p_name = get_mx_provider(parent_domain)
        
        if p_status in ["google", "office365"]:
            domain, provider_status, provider_name = parent_domain, p_status, p_name
        elif provider_status == "not_set_up" and p_status != "not_set_up":
            domain, provider_status, provider_name = parent_domain, p_status, p_name

    if provider_status == "not_set_up": 
        return None

    provider = provider_status if provider_status in ["google", "office365"] else None
    results = []
    
    employees = data.get("employees", [])
    for emp in employees:
        name = emp.get("name")
        if not name: continue
        
        perms_dict = get_permutations_dict(name, domain)
        if not perms_dict: continue
        
        prioritized = [k for k in overall_successful_formats if k in perms_dict]
        others = [k for k in perms_dict if k not in prioritized]
        
        hit = None
        for fmt in prioritized + others:
            email = perms_dict[fmt]
            found = []
            
            if provider: 
                found = run_holehe(email, provider, proxy)
            if not found: 
                found = run_holehe(email, "amazon", proxy)
            if not found: 
                found = run_holehe(email, None, proxy)
            
            if found:
                hit = {"name": name, "email": email, "sites": found, "format": fmt}
                if fmt in overall_successful_formats: 
                    overall_successful_formats.remove(fmt)
                overall_successful_formats.insert(0, fmt)
                break
        
        if hit: 
            results.append(hit)

    if not results: 
        return None
    
    return {
        "company": data.get("name"),
        "domain": domain,
        "mx_provider": provider_name,
        "verified_emails": results
    }

def process_account(account_id, proxy_pool, reserved_proxies):
    """Process account with dedicated proxy"""
    print(f"\n[{account_id}] Starting processing...")
    
    # Reserve a proxy for this account
    print(f"[{account_id}] Reserving proxy...")
    proxy = reserve_proxy(proxy_pool, reserved_proxies)
    if not proxy:
        print(f"[{account_id}] ✗ Failed to reserve working proxy")
        return
    
    print(f"[{account_id}] Using proxy: {proxy[:30]}...")
    
    input_dir = Path(BASE_INPUT_DIR) / f"account_{account_id}"
    results_dir = Path(BASE_RESULTS_DIR) / f"results_{account_id}"
    os.makedirs(results_dir, exist_ok=True)
    
    if not input_dir.exists():
        print(f"[{account_id}] Input dir not found")
        return
        
    files = list(input_dir.glob("*.json"))
    print(f"[{account_id}] Found {len(files)} files")
    
    overall_formats = ["first", "first.last", "f.last"]
    processed_count = 0
    
    for f in files:
        out_file = results_dir / f"verified_{f.name}"
        if out_file.exists(): 
            continue
            
        res = process_file_logic(f, overall_formats, proxy)
        if res:
            with open(out_file, "w") as j: 
                json.dump(res, j, indent=2)
        processed_count += 1
        
    print(f"[{account_id}] ✓ Completed. Processed {processed_count} new files")
    
    # Generate summary
    all_res = []
    for r in results_dir.glob("verified_*.json"):
        try:
            with open(r) as j: 
                all_res.append(json.load(j))
        except: 
            pass
        
    with open(results_dir / f"final_report_{account_id}.json", "w") as rf:
        json.dump(all_res, rf, indent=2)

def main():
    print("="*60)
    print("PARALLEL EMAIL VERIFICATION WITH DEDICATED PROXIES")
    print("="*60)
    
    # Load proxy pool
    proxy_pool = load_proxies()
    print(f"\nLoaded {len(proxy_pool)} proxies from pool")
    
    # Use Manager for shared state across processes
    with Manager() as manager:
        reserved_proxies = manager.list()
        
        print(f"\nStarting parallel verification for {len(ACCOUNTS)} accounts...")
        print("Each account will reserve and validate its own proxy\n")
        
        with ProcessPoolExecutor(max_workers=len(ACCOUNTS)) as executor:
            futures = {
                executor.submit(process_account, acc, proxy_pool, reserved_proxies): acc 
                for acc in ACCOUNTS
            }
            
            for future in as_completed(futures):
                acc = futures[future]
                try:
                    future.result()
                    print(f"\n✓ Account {acc} finished successfully")
                except Exception as e:
                    print(f"\n✗ Account {acc} failed: {e}")
    
    print("\n" + "="*60)
    print("ALL ACCOUNTS COMPLETE")
    print("="*60)

if __name__ == "__main__":
    main()
