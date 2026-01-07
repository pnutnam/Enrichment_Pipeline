import json
import os
import subprocess
from pathlib import Path

CONTACTS_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"

def get_mx_provider(domain):
    """Perform a fast MX lookup and return the provider type or primary host."""
    try:
        # Using dig for fast results
        result = subprocess.run(["dig", "MX", domain, "+short"], capture_output=True, text=True, timeout=5)
        mx_output = result.stdout.lower().strip()
        
        if not mx_output:
            return "None (No MX Records)"
            
        if "google" in mx_output:
            return "Google Workspace"
        elif "outlook" in mx_output or "protection.outlook.com" in mx_output:
            return "Microsoft Office 365"
        else:
            # Get the hostname from the first MX record
            # Format usually: 10 mail.example.com.
            lines = mx_output.splitlines()
            first_host = lines[0].split()[-1].rstrip('.')
            return f"Other ({first_host})"
    except Exception as e:
        return f"Error ({str(e)})"

def update_mx_records():
    files = list(Path(CONTACTS_DIR).glob("*_linkedin_data.json"))
    if not files:
        print("[!] No JSON files found.")
        return

    print(f"[*] Found {len(files)} files. Starting MX update...")

    for f_path in files:
        print(f"[*] Processing {f_path.name}...")
        
        with open(f_path, "r", encoding='utf-8') as f:
            data = json.load(f)
        
        # Determine domain from URL or website field
        website = data.get("website") or data.get("url") or ""
        domain = website.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0].strip()
        
        if not domain:
            print(f"    [!] Could not determine domain for {f_path.name}")
            continue
            
        provider = get_mx_provider(domain)
        data["email_provider"] = provider
        
        # Save back, preserving all other fields (like emails)
        with open(f_path, "w", encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
            
        print(f"    [SUCCESS] Provider: {provider}")

if __name__ == "__main__":
    update_mx_records()
