import json
import subprocess
import os
import random
import asyncio

# Paths
DATA_FILE = "/home/nate/.gemini/antigravity/scratch/linkedin_scraper/hickorymechanical_com_linkedin_data.json"
HOLEHE_REPO_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"

# Residential Proxy Config
RESIDENTIAL_PROXY = "http://q17m6i5afhf8iao:eri4eebq4ccg52q@rp.scrapegw.com:6060"

def get_mx_provider(domain):
    print(f"[*] Checking MX records for {domain}...")
    try:
        # Use dig directly for zero-proxy cost
        result = subprocess.run(["dig", "MX", domain, "+short"], capture_output=True, text=True)
        mx_output = result.stdout.lower()
        if "google" in mx_output:
            print(f"    [INFO] Detected Google Workspace")
            return "google"
        if "outlook" in mx_output or "protection.outlook.com" in mx_output:
            print(f"    [INFO] Detected Office 365")
            return "office365"
    except Exception as e:
        print(f"    [!] MX check failed: {e}")
    return None

def get_permutations_dict(full_name, domain):
    parts = full_name.lower().split()
    if len(parts) < 1:
        return {}
    
    first = parts[0]
    last = parts[-1] if len(parts) > 1 else ""
    f = first[0]
    l = last[0] if last else ""
    
    perms = {
        "first": f"{first}@{domain}",
    }
    if last:
        perms.update({
            "first.last": f"{first}.{last}@{domain}",
            "f_last": f"{f}{last}@{domain}",
            "f.last": f"{f}.{last}@{domain}",
            "first_l": f"{first}{l}@{domain}",
            "firstlast": f"{first}{last}@{domain}",
            "first_underscore_last": f"{first}_{last}@{domain}",
            "last.first": f"{last}.{first}@{domain}"
        })
    
    if first in ["thomas", "tom"]:
        perms["tom"] = f"tom@{domain}"
        if last:
            perms["tom.last"] = f"tom.{last}@{domain}"
    
    return perms

def run_holehe(email, sites=None):
    site_str = f" ({sites})" if sites else ""
    print(f"[*] Checking {email}{site_str}...")
    env = os.environ.copy()
    env["HOLEHE_PROXY"] = RESIDENTIAL_PROXY
    cmd = ["./venv/bin/python3", "-c", "import holehe.core; holehe.core.main()", 
           "--no-color", "--no-clear", "--only-used", "--stop-on-first-hit"]
    if sites:
        cmd.extend(["--sites", sites])
    cmd.append(email)
    
    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=HOLEHE_REPO_DIR)
        output = result.stdout
        found = []
        for line in output.splitlines():
            if line.startswith("[+]") and "Email used" not in line:
                found.append(line.replace("[+] ", "").strip())
        return found
    except Exception as e:
        print(f"[!] Error running holehe for {email}: {e}")
        return []

async def main():
    if not os.path.exists(DATA_FILE):
        print(f"[!] Data file not found: {DATA_FILE}")
        return

    with open(DATA_FILE, "r") as f:
        data = json.load(f)
    
    domain = data.get("website", "").replace("https://", "").replace("http://", "").replace("www.", "").strip("/")
    employees = data.get("employees", [])
    
    # 1. Direct MX Check
    provider = get_mx_provider(domain)
    
    results = {}
    successful_formats = ["first", "f_last", "tom"] # Initial guesses based on previous run
    
    for emp in employees:
        name = emp.get("name")
        print(f"\n[#] Processing {name}...")
        perms_dict = get_permutations_dict(name, domain)
        results[name] = []
        
        # Prioritize successful formats
        sorted_keys = []
        for fmt in successful_formats:
            if fmt in perms_dict:
                sorted_keys.append(fmt)
        
        for fmt in perms_dict:
            if fmt not in sorted_keys:
                sorted_keys.append(fmt)
        
        found_hit = False
        for fmt in sorted_keys:
            email = perms_dict[fmt]
            
            # --- STAGE 1: Primiary Provider ---
            if provider:
                found = run_holehe(email, sites=provider)
                if found:
                    found_hit = True
            
            # --- STAGE 2: Amazon ---
            if not found_hit:
                found = run_holehe(email, sites="amazon")
                if found:
                    found_hit = True
            
            # --- STAGE 3: All Others (Parallel) ---
            if not found_hit:
                # We skip O365, Google, and Amazon to save bandwidth
                skip_sites = ["amazon"]
                if provider == "office365": skip_sites.append("office365")
                if provider == "google": skip_sites.append("google")
                
                # For simplicity, we just run all for now, but holehe core already minimizes
                # If we really want to be surgical, we'd list them all EXCEPT the ones tried
                # But Stage 1 & 2 cover 90% of hits.
                found = run_holehe(email) 
                if found:
                    found_hit = True
            
            if found_hit:
                print(f"    [FOUND] {email}: {', '.join(found)}")
                results[name].append({"email": email, "sites": found})
                
                if fmt not in successful_formats:
                    print(f"    [*] Learning successful format: {fmt}")
                    successful_formats.insert(0, fmt)
                break
            else:
                print(f"    [-] {email}: No usage found.")
                
    print("\n" + "="*50)
    print("VERIFICATION COMPLETE")
    print("="*50)
    
    found_any = False
    for name, findings in results.items():
        if findings:
            found_any = True
            print(f"\n{name}:")
            for f in findings:
                print(f"  - {f['email']} ({', '.join(f['sites'])})")
    
    if not found_any:
        print("\nNo verified emails found.")

if __name__ == "__main__":
    asyncio.run(main())
