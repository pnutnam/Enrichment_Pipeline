import os
import json
import logging
import subprocess
import time
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', 
                    handlers=[logging.FileHandler("debug_log.txt", mode="w"), logging.StreamHandler()])
logger = logging.getLogger(__name__)

import sys
TEST_FILE = sys.argv[1] if len(sys.argv) > 1 else None

# Paths
INPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")
HOLEHE_REPO_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"
HOLEHE_VENV = "/home/nate/.gemini/antigravity/scratch/holehe_repo/venv/bin/python3"
RESIDENTIAL_PROXY = "http://q17m6i5afhf8iao:eri4eebq4ccg52q@rp.scrapegw.com:6060"

# User-restricted 13 sites
TARGET_SITES = "office365,hubspot,eventbrite,zoho,wordpress,amazon,adobe,lastpass,twitter,instagram,snapchat,github,docker"

# Shared state
lock = threading.Lock()
summary = {
    "found": [],
    "mx_no_hits": [],
    "no_mx": []
}
global_format_priority = ["first", "f_last", "first.last"]

def get_mx_provider(domain):
    try:
        result = subprocess.run(["dig", "MX", domain, "+short"], capture_output=True, text=True, timeout=10)
        mx_output = result.stdout.lower()
        if mx_output.strip():
            if "google" in mx_output: return "google_workspace"
            if "outlook" in mx_output or "protection.outlook.com" in mx_output: return "office365"
            return "other"
    except Exception as e:
        logger.error(f"MX check error for {domain}: {e}")
    return None

def get_permutations(name, domain):
    parts = name.lower().split()
    if not parts: return []
    first = parts[0]
    last = parts[-1] if len(parts) > 1 else ""
    f = first[0]
    perms = []
    perms.append({"email": f"{first}@{domain}", "format": "first"})
    if last:
        perms.append({"email": f"{first}.{last}@{domain}", "format": "first.last"})
        perms.append({"email": f"{f}{last}@{domain}", "format": "f_last"})
        perms.append({"email": f"{first}{last}@{domain}", "format": "firstlast"})
        perms.append({"email": f"{f}.{last}@{domain}", "format": "f.last"})
        perms.append({"email": f"{first}_{last}@{domain}", "format": "first_last"})
    return perms

def run_holehe(email):
    env = os.environ.copy()
    env["HOLEHE_PROXY"] = RESIDENTIAL_PROXY
    cmd = [HOLEHE_VENV, "-c", "import holehe.core; holehe.core.main()", 
           "--no-color", "--no-clear", "--only-used", "--stop-on-first-hit",
           "--sites", TARGET_SITES, email]
    try:
        result = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=HOLEHE_REPO_DIR, timeout=90)
        if result.returncode != 0:
            return []
        found_sites = []
        for line in result.stdout.splitlines():
            if line.startswith("[+]") and "Email used" not in line:
                site = line.replace("[+] ", "").split(" / ")[0].strip()
                if site: found_sites.append(site)
        return found_sites
    except Exception:
        return []

def process_file(json_file):
    logger.info(f"Processing {json_file.name}...")
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        domain_raw = data.get("website") or ""
        domain = domain_raw.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0].strip()
        
        if not domain:
            return
        
        mx_type = get_mx_provider(domain)
        if not mx_type:
            with lock: summary["no_mx"].append(domain)
            return

        employees = data.get("employees", [])
        if not employees: return

        local_successful_format = None
        domain_hits = []
        
        for emp in employees:
            name = emp.get("name")
            if not name: continue
            
            perms = get_permutations(name, domain)
            
            with lock:
                priority = global_format_priority.copy()
            
            priority_order = []
            if local_successful_format:
                priority_order.append(local_successful_format)
            for fmt in priority:
                if fmt not in priority_order:
                    priority_order.append(fmt)
            
            sorted_perms = sorted(perms, key=lambda x: priority_order.index(x["format"]) if x["format"] in priority_order else 999)
            
            hit_found = False
            for p in sorted_perms:
                email = p["email"]
                fmt = p["format"]
                
                found_sites = run_holehe(email)
                if found_sites:
                    logger.info(f"  [MATCH] {email} ({domain}) | Sites: {', '.join(found_sites)}")
                    emp["verified_email"] = email
                    emp["email_sources"] = found_sites
                    domain_hits.append({"name": name, "email": email, "sites": found_sites})
                    hit_found = True
                    
                    if not local_successful_format:
                        local_successful_format = fmt
                    
                    with lock:
                        if fmt in global_format_priority:
                            global_format_priority.remove(fmt)
                        global_format_priority.insert(0, fmt)
                    break
        
        if domain_hits:
            with lock: summary["found"].extend(domain_hits)
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
        else:
            with lock: summary["mx_no_hits"].append(domain)
            
    except Exception as e:
        logger.error(f"Error processing {json_file}: {e}")

def main():
    json_files = list(INPUT_DIR.glob("*_linkedin_data.json"))
    if TEST_FILE:
        json_files = [f for f in json_files if TEST_FILE in f.name]
    logger.info(f"Starting parallel validation for {len(json_files)} files...")
    
    with ThreadPoolExecutor(max_workers=5) as executor:
        future_to_file = {executor.submit(process_file, f): f for f in json_files}
        for future in as_completed(future_to_file):
            future.result()

    # Final Report
    report_path = Path("email_validation_summary.txt")
    with open(report_path, "w") as f:
        f.write("=== EMAIL VALIDATION SUMMARY ===\n\n")
        f.write("--- FOUND EMAILS ---\n")
        # Sort found by domain
        sorted_hits = sorted(summary["found"], key=lambda x: x["email"].split("@")[-1])
        for hit in sorted_hits:
            f.write(f"- {hit['name']} ({hit['email']}) | Sources: {', '.join(hit['sites'])}\n")
        f.write("\n--- DOMAINS WITH MX BUT NO HITS ---\n")
        for d in sorted(summary["mx_no_hits"]): f.write(f"- {d}\n")
        f.write("\n--- DOMAINS WITH NO MX (SKIPPED) ---\n")
        for d in sorted(summary["no_mx"]): f.write(f"- {d}\n")
    
    logger.info(f"Validation complete. Report saved to {report_path}")

if __name__ == "__main__":
    main()
