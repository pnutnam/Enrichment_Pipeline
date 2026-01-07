import json
import os
from pathlib import Path

# Config
ACCOUNTS = [151, 153, 159, 164, 165, 170, 172, 191]
RESULTS_BASE = "/home/nate/.gemini/antigravity/scratch/holehe_repo"
CONTACTS_BASE = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"

def update_account_records(account_id):
    results_dir = Path(RESULTS_BASE) / f"results_{account_id}"
    contacts_dir = Path(CONTACTS_BASE) / f"account_{account_id}"
    
    if not results_dir.exists():
        print(f"[{account_id}] Results directory not found: {results_dir}")
        return

    verified_files = list(results_dir.glob("verified_*.json"))
    if not verified_files:
        print(f"[{account_id}] No verified files found.")
        return

    print(f"[{account_id}] Updating {len(verified_files)} files...")
    updated_count = 0
    total_emails = 0
    
    for v_file in verified_files:
        original_filename = v_file.name.replace("verified_", "")
        target_file = contacts_dir / original_filename
        
        if not target_file.exists():
            continue
            
        try:
            with open(v_file, "r") as f: ver_data = json.load(f)
            with open(target_file, "r") as f: target_data = json.load(f)
                
            # Update MX Provider
            target_data["email_provider"] = ver_data.get("mx_provider", "Unknown")
            
            # Update Employees
            changed = False
            verified_list = ver_data.get("verified_emails", [])
            employees = target_data.get("employees", [])
            
            for verified in verified_list:
                v_email = verified.get("email")
                v_sites = verified.get("sites", [])
                
                for emp in employees:
                    if emp.get("name") == verified.get("name"):
                        emp["email"] = v_email
                        emp["email_verification_source"] = ", ".join(v_sites)
                        changed = True
                        total_emails += 1
                        break
            
            # Save if changed OR to capture MX provider
            with open(target_file, "w", encoding='utf-8') as f:
                json.dump(target_data, f, indent=4, ensure_ascii=False)
            
            if changed: updated_count += 1
            
        except Exception as e:
            print(f"[{account_id}] Error {original_filename}: {e}")

    print(f"[{account_id}] COMPLETE. Files Updated: {updated_count}. Verified Emails: {total_emails}")

def main():
    print("Starting Multi-Account Update...")
    for acc in ACCOUNTS:
        update_account_records(acc)
    print("All updates finished.")

if __name__ == "__main__":
    main()
