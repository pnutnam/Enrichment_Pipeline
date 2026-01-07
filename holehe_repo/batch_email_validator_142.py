import json
import subprocess
import os
import random
import asyncio
from pathlib import Path

# Paths
INPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_142"
RESULTS_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo/results_142"
HOLEHE_REPO_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"

# Residential Proxy Config (Use same hardcoded one as original script for consistency)
RESIDENTIAL_PROXY = "http://q17m6i5afhf8iao:eri4eebq4ccg52q@rp.scrapegw.com:6060"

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
    # Remove non-alphanumeric chars from names for email format safety
    first = "".join(c for c in first if c.isalnum())
    
    last = parts[-1] if len(parts) > 1 else ""
    last = "".join(c for c in last if c.isalnum())
    
    if not first: return {}

    f = first[0]
    l = last[0] if last else ""
    
    # Core permutations
    perms = {
        "first": f"{first}@{domain}",
    }
    if last:
        perms.update({
            "first.last": f"{first}.{last}@{domain}",
            "f_last": f"{first}_{last}@{domain}", # Corrected key logic for consistency
            "f.last": f"{f}.{last}@{domain}",
            "first_l": f"{first}{l}@{domain}",
            "firstlast": f"{first}{last}@{domain}",
        })
    
    return perms

def run_holehe(email, sites=None):
    env = os.environ.copy()
    env["HOLEHE_PROXY"] = RESIDENTIAL_PROXY
    
    # Command to run holehe from venv
    cmd = ["./venv/bin/python3", "-c", "import holehe.core; holehe.core.main()", 
           "--no-color", "--no-clear", "--only-used", "--stop-on-first-hit"]
    if sites:
        cmd.extend(["--sites", sites])
    cmd.append(email)
    
    try:
        # Run in HOLEHE_REPO_DIR so it finds ./venv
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
    
    try:
        with open(file_path, "r") as f:
            data = json.load(f)
    except Exception as e:
        print(f"[!] Failed to load JSON: {e}")
        return None
    
    # Determine domain logic - try resolved first, then original website
    domain_raw = data.get("resolved_website") or data.get("website", "")
    if not domain_raw:
        print(f"[!] No website/domain found for {file_path.name}")
        return None

    domain = domain_raw.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0].strip()
    if not domain:
        print(f"[!] Could not determine valid domain from {domain_raw}")
        return None

    employees = data.get("employees", [])
    if not employees:
        print(f"[!] No employees found in {file_path.name}")
        return None

    # 1. MX Check (Bandwidth Saver)
    provider_status, provider_name = get_mx_provider(domain)
    
    if provider_status == "not_set_up" or (provider_status == "other" and domain.count('.') > 1):
        # OPTIMIZATION: If subdomain fails or is generic (Sendgrid etc), try PARENT domain
        # e.g. e.read.ai (Sendgrid) -> read.ai (Google)
        # Simple heuristic: strip first part
        parts = domain.split('.')
        parent_domain = ".".join(parts[1:])
        
        print(f"    [OPTIMIZATION] Checking parent domain: {parent_domain}")
        p_status, p_name = get_mx_provider(parent_domain)
        
        if p_status in ["google", "office365"]:
            print(f"    [SWITCH] Switching to parent domain {parent_domain} ({p_status})")
            domain = parent_domain
            provider_status = p_status
            provider_name = p_name
        elif provider_status == "not_set_up" and p_status != "not_set_up":
             # If original was dead but parent is alive (even if other), use parent
             print(f"    [SWITCH] Switching to parent domain {parent_domain} (Alive)")
             domain = parent_domain
             provider_status = p_status
             provider_name = p_name

    if provider_status == "not_set_up":
        print(f"    [SKIP] Domain {domain} has no MX records. Flagging as not set up for email.")
        return {
            "company": data.get("name"),
            "domain": domain,
            "mx_provider": "None",
            "status": "not set up for email",
            "verified_emails": []
        }

    # Map provider for targeted check
    provider = provider_status if provider_status in ["google", "office365"] else None
    
    results = []
    
    for emp in employees:
        name = emp.get("name")
        if not name: continue
        
        print(f"\n[#] Verifying {name} ({domain})...")
        perms_dict = get_permutations_dict(name, domain)
        if not perms_dict:
            continue
        
        # Sort permutations by GLOBAL success (Bandwidth Saver - try most likely first)
        prioritized_keys = [k for k in overall_successful_formats if k in perms_dict]
        remaining_keys = [k for k in perms_dict if k not in prioritized_keys]
        sorted_keys = prioritized_keys + remaining_keys
        
        hit = None
        for fmt in sorted_keys:
            email = perms_dict[fmt]
            found_sites = []
            
            # STAGE 1: Provider Specific (High Yield)
            if provider:
                found_sites = run_holehe(email, sites=provider)
            
            # STAGE 2: Amazon (High Yield / General)
            if not found_sites:
                found_sites = run_holehe(email, sites="amazon")
            
            # STAGE 3: Full Scan (Fallback)
            # Only run if absolutely necessary. Holehe-lite stops on first hit anyway.
            if not found_sites:
                # To be super conservative with bandwidth, we can skip full scan if we are worried,
                # but "stop-on-first-hit" is already optimization. 
                # Let's run it.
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
    
    # Process all JSON files in account 142
    json_files = list(input_path.glob("*.json"))
    
    if not json_files:
        print(f"[!] No JSON files found in {INPUT_DIR}")
        return

    print(f"Found {len(json_files)} files to process for Account 142")

    all_results = []
    # Seed with common formats
    overall_successful_formats = ["first", "first.last", "f.last"] 
    
    for i, file in enumerate(json_files):
        # RESUME LOGIC
        out_file = Path(RESULTS_DIR) / f"verified_{file.name}"
        if out_file.exists():
            print(f"Skipping {file.name} (Already verified)")
            try:
                with open(out_file) as f:
                    all_results.append(json.load(f))
            except: pass
            continue

        print(f"\nProcessing {i+1}/{len(json_files)}...")
        res = process_file(file, overall_successful_formats)
        if res:
            all_results.append(res)
            # Save intermediate result
            out_file = Path(RESULTS_DIR) / f"verified_{file.name}"
            with open(out_file, "w") as f:
                json.dump(res, f, indent=2)

    # Final Summary
    summary_file = Path(RESULTS_DIR) / "final_verification_report_142.json"
    with open(summary_file, "w") as f:
        json.dump(all_results, f, indent=2)
    
    print(f"\n\n{'='*60}")
    print(f"BATCH VERIFICATION COMPLETE for Account 142")
    print(f"Report saved to: {summary_file}")
    print(f"{'='*60}")

if __name__ == "__main__":
    asyncio.run(main())
