import subprocess
import re
import sys

emails = [
    "dale@reladyne.com",
    "daniel.k@foxmarketingcompany.com",
    "daniel@foxmarketingcompany.com",
    "danielklotz@foxmarketingcompany.com",
    "fred@vectormarketing.com",
    "fred_glaeser@vectormarketing.com",
    "fredglaeser@vectormarketing.com",
    "george@gosafeguard.com",
    "gosia@astoriamediagroup.com",
    "holly@h2msolutions.com",
    "james@astoriamediagroup.com",
    "johnston.elizabeth@foxmarketingcompany.com",
    "justin@astoriamediagroup.com",
    "katrina@foxmarketingcompany.com",
    "kayjennifer@gosafeguard.com",
    "kenpiddington@reladyne.com",
    "klotz.daniel@foxmarketingcompany.com",
    "lorenc.toby@vectormarketing.com",
    "mcculloughtammi@gosafeguard.com",
    "scottcrenshaw@gosafeguard.com",
    "steve.phillips@reladyne.com",
    "toby@vectormarketing.com",
    "tobylorenc@vectormarketing.com",
    "tprusha@foxmarketingcompany.com",
    "treyharper@reladyne.com"
]

results = {}

print(f"Scanning {len(emails)} emails...")

for email in emails:
    print(f"Checking {email}...")
    try:
        # We use the python command that worked previously
        cmd = ["./venv/bin/python3", "-c", "import holehe.core; holehe.core.main()", "--no-color", "--no-clear", email]
        result = subprocess.run(
            cmd, 
            cwd="/home/nate/.gemini/antigravity/scratch/holehe_repo",
            capture_output=True,
            text=True
        )
        
        output = result.stdout
        # Parse output for [+] which indicates found
        found_sites = []
        for line in output.splitlines():
            if line.startswith("[+]") and "Email used" not in line:
                # Format is "[+] domain.com" or "[+] domain.com / info"
                parts = line.split(" ")
                if len(parts) > 1:
                    site = parts[1]
                    found_sites.append(site)
        
        if found_sites:
            results[email] = found_sites
        
    except Exception as e:
        print(f"Error checking {email}: {e}")

print("\n--- SUMMARY ---")
for email, sites in results.items():
    print(f"{email}: {', '.join(sites)}")

if not results:
    print("No matches found for any email.")
