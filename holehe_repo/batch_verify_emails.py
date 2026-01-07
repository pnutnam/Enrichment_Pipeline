import json
import subprocess
import os
import random
import asyncio
from pathlib import Path

# Paths
INPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"
RESULTS_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo/results"
HOLEHE_REPO_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"

# Residential Proxy Config (from verify_hickory.py)
RESIDENTIAL_PROXY = "http://q17m6i5afhf8iao:eri4eebq4ccg52q@rp.scrapegw.com:6060"

# Target sites for initial probing
COMMON_SITES = ["amazon", "twitter", "instagram", "snapchat", "github", "hubspot"]

def get_mx_provider(domain):
    print(f"[*] Checking MX records for {domain}...")
    try:
        result = subprocess.run(["dig", "MX", domain, "+short"], capture_output=True, text=True)
        mx_output = result.stdout.lower().strip()
        if not mx_output:
            return "not_set_up", "none"
        if "google" in mx_output:
            return "google", "google_workspace"
        if "outlook" in mx_output or "protection.outlook.com" in mx_output:
            return "office365", "microsoft_office_365"
        return "other", mx_output.split("\n")[0].split()[-1] # Return the first MX hostname
    except Exception as e:
        print(f"    [!] MX check failed: {e}")
    return "check_failed", "error"

def get_permutations_dict(full_name, domain):
    parts = full_name.lower().split()
    if len(parts) < 1:
        return {}
    
    first = parts[0]
    last = parts[-1] if len(parts) > 1 else ""
    f = first[0]
    l = last[0] if last else ""
    
    # Core permutations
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
        })
    
    return perms

def run_holehe(email, sites=None):
    env = os.environ.copy()
    env["HOLEHE_PROXY"] = RESIDENTIAL_PROXY
    # Use the same setup as verify_hickory.py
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

def process_file(file_path, overall_successful_formats):
    print(f"\n{'='*60}")
    print(f"Processing File: {file_path.name}")
    print(f"{'='*60}")
    
    with open(file_path, "r") as f:
        data = json.load(f)
    
    domain_raw = data.get("website", "")
    domain = domain_raw.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0].strip()
    if not domain:
        print(f"[!] Could not determine domain for {file_path.name}")
        return None

    employees = data.get("employees", [])
    if not employees:
        print(f"[!] No employees found in {file_path.name}")
        return None

    # 1. MX Check
    provider_status, provider_name = get_mx_provider(domain)
    
    if provider_status == "not_set_up":
        print(f"    [SKIP] Domain {domain} has no MX records. Flagging as not set up for email.")
        return {
            "company": data.get("name"),
            "domain": domain,
            "mx_provider": "None",
            "status": "not set up for email",
            "verified_emails": []
        }

    provider = provider_status if provider_status in ["google", "office365"] else None
    
    results = []
    
    for emp in employees:
        name = emp.get("name")
        if not name: continue
        
        print(f"\n[#] Verifying {name} ({domain})...")
        perms_dict = get_permutations_dict(name, domain)
        
        # Sort permutations by global success (overall_successful_formats)
        prioritized_keys = [k for k in overall_successful_formats if k in perms_dict]
        remaining_keys = [k for k in perms_dict if k not in prioritized_keys]
        sorted_keys = prioritized_keys + remaining_keys
        
        hit = None
        for fmt in sorted_keys:
            email = perms_dict[fmt]
            found_sites = []
            
            # STAGE 1: Provider
            if provider:
                found_sites = run_holehe(email, sites=provider)
            
            # STAGE 2: Amazon (High Yield)
            if not found_sites:
                found_sites = run_holehe(email, sites="amazon")
            
            # STAGE 3: Full Scan (Optional/Parallel as per user request in other project)
            # To keep it efficient, we stop if we found anything.
            if not found_sites:
                found_sites = run_holehe(email)
            
                if found_sites:
                    print(f"    [FOUND] {email}: {', '.join(found_sites)}")
                    hit = {"name": name, "email": email, "sites": found_sites, "format": fmt}
                    
                    # Learn ANY successful format for global prioritization
                    if fmt in overall_successful_formats:
                        overall_successful_formats.remove(fmt)
                    overall_successful_formats.insert(0, fmt)
                    break
            else:
                print(f"    [-] {email}: No hit.")
        
        if hit:
            results.append(hit)
            
    return {
        "company": data.get("name"),
        "domain": domain,
        "mx_provider": provider_name,
        "verified_emails": results
    }

async def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)
    input_path = Path(INPUT_DIR)
    json_files = list(input_path.glob("*_linkedin_data.json"))
    
    if not json_files:
        print(f"[!] No JSON files found in {INPUT_DIR}")
        return

    all_results = []
    overall_successful_formats = ["first", "f_last", "first.last"] # Seed
    
    for file in json_files:
        res = process_file(file, overall_successful_formats)
        if res:
            all_results.append(res)
            # Save intermediate result
            out_file = Path(RESULTS_DIR) / f"verified_{file.name}"
            with open(out_file, "w") as f:
                json.dump(res, f, indent=2)

    # Final Summary
    summary_file = Path(RESULTS_DIR) / "final_verification_report.json"
    with open(summary_file, "w") as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n\n{'='*60}")
    print(f"BATCH VERIFICATION COMPLETE")
    print(f"Report saved to: {summary_file}")
    print(f"{'='*60}")

if __name__ == "__main__":
    asyncio.run(main())
