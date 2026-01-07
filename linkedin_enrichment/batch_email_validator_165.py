import os
import json
import logging
import subprocess
import time
import threading
import re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', 
                    handlers=[logging.FileHandler("email_discovery_165.log", mode="w"), logging.StreamHandler()])
logger = logging.getLogger(__name__)

# Paths
INPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165")
HOLEHE_REPO_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"
HOLEHE_VENV = "/home/nate/.gemini/antigravity/scratch/holehe_repo/venv/bin/python3"
RESIDENTIAL_PROXY = "http://q17m6i5afhf8iao:eri4eebq4ccg52q@rp.scrapegw.com:6060"

# Target sites for validation
TARGET_SITES = "office365,hubspot,eventbrite,zoho,wordpress,amazon,adobe,lastpass,twitter,instagram,snapchat,github,docker"

# Shared state
lock = threading.Lock()
summary = {
    "total_employees": 0,
    "verified_emails": 0,
    "source_counts": Counter(),
    "format_counts": Counter(),
    "domains_processed": 0,
    "no_mx": []
}

global_format_priority = ["first", "f_last", "first.last", "firstlast", "f.last", "first_last"]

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
    # Basic cleaning
    name = re.sub(r'\W+', ' ', name)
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

import re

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
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Process Account 165
        if data.get("account_id") != 165:
            return

        logger.info(f"Processing Account 165: {json_file.name}")
        
        # Use resolved_website if available, otherwise website
        domain_raw = data.get("resolved_website") or data.get("website") or ""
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
        
        updated = False
        for emp in employees:
            with lock: summary["total_employees"] += 1
            
            name = emp.get("name")
            if not name: continue
            
            # Skip if already verified
            if emp.get("verified_email"):
                with lock: 
                    summary["verified_emails"] += 1
                    for s in emp.get("email_sources", []):
                        summary["source_counts"][s] += 1
                continue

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
            
            for p in sorted_perms:
                email = p["email"]
                fmt = p["format"]
                
                found_sites = run_holehe(email)
                if found_sites:
                    logger.info(f"  [FOUND] {email} | Sources: {', '.join(found_sites)}")
                    emp["verified_email"] = email
                    emp["email_sources"] = found_sites
                    updated = True
                    
                    with lock:
                        summary["verified_emails"] += 1
                        summary["format_counts"][fmt] += 1
                        for s in found_sites:
                            summary["source_counts"][s] += 1
                        
                        # Apply smart learning
                        if fmt in global_format_priority:
                            global_format_priority.remove(fmt)
                        global_format_priority.insert(0, fmt)
                    
                    if not local_successful_format:
                        local_successful_format = fmt
                    break
        
        if updated:
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)
        
        with lock: summary["domains_processed"] += 1
            
    except Exception as e:
        logger.error(f"Error processing {json_file}: {e}")

def main():
    json_files = list(INPUT_DIR.glob("*_linkedin_data.json"))
    logger.info(f"Scanning {len(json_files)} files for Account 215...")
    
    with ThreadPoolExecutor(max_workers=5) as executor:
        future_to_file = {executor.submit(process_file, f): f for f in json_files}
        for future in as_completed(future_to_file):
            future.result()

    # Final Summary Report
    report_path = Path("email_discovery_summary_165.md")
    success_rate = (summary["verified_emails"] / summary["total_employees"] * 100) if summary["total_employees"] > 0 else 0
    
    with open(report_path, "w") as f:
        f.write("# Account 165 Email Discovery Summary\n\n")
        f.write(f"- **Total Employees Scanned**: {summary['total_employees']}\n")
        f.write(f"- **Verified Emails Found**: {summary['verified_emails']}\n")
        f.write(f"- **Success Rate**: {success_rate:.2f}%\n")
        f.write(f"- **Domains Processed**: {summary['domains_processed']}\n\n")
        
        f.write("## 🎯 Success by Source\n")
        f.write("| Source | Hits |\n")
        f.write("| :--- | :--- |\n")
        for source, count in summary["source_counts"].most_common():
            f.write(f"| {source} | {count} |\n")
        
        f.write("\n## 📧 Effective Email Formats\n")
        f.write("| Format | Successes |\n")
        f.write("| :--- | :--- |\n")
        for fmt, count in summary["format_counts"].most_common():
            f.write(f"| {fmt} | {count} |\n")
            
        if summary["no_mx"]:
            f.write("\n## ⚠️ Domains with No MX (Skipped)\n")
            for d in sorted(summary["no_mx"]):
                f.write(f"- {d}\n")
    
    logger.info(f"Validation complete. Summary report saved to {report_path}")

if __name__ == "__main__":
    main()
