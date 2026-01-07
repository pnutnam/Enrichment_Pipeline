import json
import os
from pathlib import Path

# Paths
RESULTS_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo/results_142"
CONTACTS_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_142"

def update_account_142_records():
    results_path = Path(RESULTS_DIR)
    contacts_path = Path(CONTACTS_DIR)
    
    if not results_path.exists():
        print(f"[!] Results directory not found: {RESULTS_DIR}")
        return

    # Iterate over verified_*.json files
    verified_files = list(results_path.glob("verified_*.json"))
    
    if not verified_files:
        print(f"[!] No verified result files found in {RESULTS_DIR}")
        return

    print(f"Found {len(verified_files)} verified result files. Starting update...")
    
    updated_count = 0
    email_hits_count = 0
    
    for v_file in verified_files:
        # Extract original filename: verified_FILENAME -> FILENAME
        original_filename = v_file.name.replace("verified_", "")
        target_file = contacts_path / original_filename
        
        if not target_file.exists():
            print(f"[!] Target file not found: {target_file}")
            continue
            
        try:
            with open(v_file, "r") as f:
                ver_data = json.load(f)
                
            with open(target_file, "r") as f:
                target_data = json.load(f)
                
            # Update Data
            mx_provider = ver_data.get("mx_provider", "Unknown")
            target_data["email_provider"] = mx_provider
            
            verified_list = ver_data.get("verified_emails", [])
            file_updated = False
            
            employees = target_data.get("employees", [])
            for verified in verified_list:
                v_name = verified.get("name")
                v_email = verified.get("email")
                v_sites = verified.get("sites", [])
                
                for emp in employees:
                    if emp.get("name") == v_name:
                        emp["email"] = v_email
                        emp["email_verification_source"] = ", ".join(v_sites)
                        file_updated = True
                        email_hits_count += 1
                        break
            
            # Always save to record MX provider info / status
            with open(target_file, "w", encoding='utf-8') as f:
                json.dump(target_data, f, indent=4, ensure_ascii=False)
            
            updated_count += 1
            if file_updated:
                 print(f"    [UPDATED] {original_filename} ({len(verified_list)} emails found)")
            
        except Exception as e:
            print(f"[!] Error updating {original_filename}: {e}")

    print(f"\n{'='*60}")
    print(f"UPDATE COMPLETE")
    print(f"Processed files: {updated_count}")
    print(f"Total verified emails merged: {email_hits_count}")
    print(f"{'='*60}")

if __name__ == "__main__":
    update_account_142_records()
