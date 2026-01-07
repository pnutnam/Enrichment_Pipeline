
import csv
import sys
import os
import subprocess
import shutil

# Ensure packages are installed
try:
    from email_validator import validate_email, EmailNotValidError
except ImportError:
    print("Installing email-validator...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "email-validator"])
    from email_validator import validate_email, EmailNotValidError

HOLEHE_PATH = shutil.which('holehe')

INPUT_FILE = "linkedin_data.csv"
OUTPUT_FILE = "final_email_leads.csv"

def get_domain_from_url(url):
    if not url: return ""
    clean = url.replace('http://', '').replace('https://', '').split('/')[0]
    return clean.replace('www.', '')

def sanitize_name(name):
    if not name: return ""
    return re.sub(r'[^a-zA-Z]', '', name)

def generate_permutations(first, last, domain):
    import re
    # clean names
    f = re.sub(r'[^a-zA-Z]', '', first).lower()
    l = re.sub(r'[^a-zA-Z]', '', last).lower()
    emails = []
    
    if not f: return []

    # Common patterns
    emails.append(f"{f}@{domain}")
    
    if l:
        emails.append(f"{f}.{l}@{domain}")
        emails.append(f"{f}{l}@{domain}")
        emails.append(f"{f[0]}{l}@{domain}")
    
    return emails

def check_holehe(email):
    """
    Returns (True, source_name) if valid, (False, "") otherwise.
    """
    if not HOLEHE_PATH:
        return False, "" 

    try:
        # Run holehe --only-used
        cmd = [HOLEHE_PATH, email, "--only-used", "--no-color"]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        if "[+]" in result.stdout:
            for line in result.stdout.splitlines():
                if "[+]" in line:
                    parts = line.split()
                    if len(parts) > 1:
                        return True, parts[1]
            return True, "Unknown Source"
            
        return False, ""
    except subprocess.TimeoutExpired:
        return False, "Timeout"
    except Exception as e:
        # print(f"Holehe error: {e}")
        return False, "Error"

def main():
    print("Starting Phase 3: Validation & Verification...")
    
    # Read Input
    rows = []
    if os.path.exists(INPUT_FILE):
        with open(INPUT_FILE, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    else:
        print(f"Error: {INPUT_FILE} not found.")
        return

    # Setup Output
    # User Request: "insert a column for python-email-validator results"
    # User Request: "save verified emails"
    # User Request: "show source"
    # User Request: NO "Permutations Checked"
    
    keys = ["Company", "Domain", "Person Name", "Title", "Validator Result", "Verified Email", "Verification Source", "Holehe Status"]
    
    with open(OUTPUT_FILE, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()

    domain_cache = {}

    for row in rows:
        source_url = row.get('Source URL', '')
        company = row.get('Company Name', '')
        person_name = row.get('Person Name', '')
        title = row.get('Person Title', '')
        
        if person_name in ["Not Found", "Unknown", "", "None"]:
            continue

        domain = get_domain_from_url(source_url)
        if not domain:
            continue

        # 1. Python Email Validator (Domain Check)
        if domain not in domain_cache:
            print(f"Validating domain: {domain}...")
            sys.stdout.flush()
            try:
                # Check a generic address to test domain deliverability
                test_email = f"postmaster@{domain}"
                validation = validate_email(test_email, check_deliverability=True)
                domain_cache[domain] = "Deliverable"
            except EmailNotValidError as e:
                domain_cache[domain] = f"Invalid: {str(e)}"
            except Exception as e:
                domain_cache[domain] = f"Error: {str(e)}"
        
        val_result = domain_cache[domain]

        # Use "Skipped" logic if domain is totally dead? 
        # User said "then and only then run the names... through the iterator"
        # Implying if validator fails, we might skip.
        
        if "Invalid" in val_result:
             print(f"Skipping {person_name} (Domain Invalid)")
             with open(OUTPUT_FILE, 'a', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=keys)
                writer.writerow({
                    "Company": company,
                    "Domain": domain,
                    "Person Name": person_name,
                    "Title": title,
                    "Validator Result": val_result,
                    "Verified Email": "",
                    "Verification Source": "",
                    "Holehe Status": "Skipped"
                })
             continue
             
        # 2. Iterator & Holehe
        parts = person_name.split()
        first = parts[0]
        last = parts[-1] if len(parts) > 1 else ""
        
        candidates = generate_permutations(first, last, domain)
        print(f"Processing {person_name} ({len(candidates)} permutations)...")
        sys.stdout.flush()

        found_email = ""
        found_source = ""
        
        for email in candidates:
            # print(f"  Checking {email}...") 
            is_valid, source = check_holehe(email)
            if is_valid:
                print(f"  [SUCCESS] {email} via {source}")
                found_email = email
                found_source = source
                break 
        
        status = "Verified" if found_email else "Not Found"

        # Write Row
        with open(OUTPUT_FILE, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writerow({
                "Company": company,
                "Domain": domain,
                "Person Name": person_name,
                "Title": title,
                "Validator Result": val_result,
                "Verified Email": found_email,
                "Verification Source": found_source,
                "Holehe Status": status
            })

    print(f"Done. Saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
