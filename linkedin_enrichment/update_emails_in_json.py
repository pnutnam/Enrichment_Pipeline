import json
import os
from pathlib import Path

# Paths
REPORT_FILE = "/home/nate/.gemini/antigravity/scratch/holehe_repo/results/final_verification_report.json"
CONTACTS_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"

def update_json_files():
    if not os.path.exists(REPORT_FILE):
        print(f"[!] Report file not found: {REPORT_FILE}")
        return

    with open(REPORT_FILE, "r") as f:
        report_data = json.load(f)

    # Dictionary to map domain to the specific filename
    # Based on current files: hickorymechanical.com -> hickorymechanical_com_linkedin_data.json
    # We can iterate through the linked_in_contacts dir to be sure.
    files = list(Path(CONTACTS_DIR).glob("*_linkedin_data.json"))
    domain_to_file = {}
    for f in files:
        # Example: hickorymechanical_com_linkedin_data.json
        # Extract domain-like part (hickorymechanical.com)
        parts = f.name.replace("_linkedin_data.json", "").split("_")
        if len(parts) >= 2:
            domain = f"{parts[0]}.{parts[1]}"
            domain_to_file[domain] = f
        else:
             # Fallback: maybe it's just one part or different format
             domain_to_file[f.name.replace("_linkedin_data.json", "").replace("_", ".")] = f

    for company_res in report_data:
        domain_name = company_res.get("domain", "").split(".")[0] # Just the name part
        verified_list = company_res.get("verified_emails", [])
        mx_provider = company_res.get("mx_provider", "Unknown")
        
        if not domain_name:
            continue

        # Find the matching file by looking for the domain name in the filename
        target_file = None
        for f in files:
            if domain_name in f.name.lower():
                target_file = f
                break
        
        if not target_file:
            print(f"[!] Could not find JSON file for domain: {domain}")
            continue

        print(f"[*] Updating {target_file.name}...")
        
        with open(target_file, "r") as f:
            data = json.load(f)
        
        # Update domain-level email provider
        data["email_provider"] = mx_provider
        
        employees = data.get("employees", [])
        updated_count = 0
        
        for verified in verified_list:
            v_name = verified.get("name")
            v_email = verified.get("email")
            v_sites = verified.get("sites", [])
            
            for emp in employees:
                if emp.get("name") == v_name:
                    emp["email"] = v_email
                    emp["email_verification_source"] = ", ".join(v_sites)
                    updated_count += 1
                    break
        
        if True: # Always save to record the email_provider even if no emails hit
            with open(target_file, "w", encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            print(f"    [SUCCESS] Updated records for {domain_name}. Provider: {mx_provider}")
        else:
            print(f"    [INFO] No matching employees found to update.")

if __name__ == "__main__":
    update_json_files()
