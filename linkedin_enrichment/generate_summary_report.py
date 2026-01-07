import os
import json
from pathlib import Path
import subprocess

INPUT_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts")

def get_mx_provider(domain):
    try:
        result = subprocess.run(["dig", "MX", domain, "+short"], capture_output=True, text=True, timeout=10)
        return result.stdout.strip() or "No MX record"
    except:
        return "MX check failed"

def generate_report():
    json_files = list(INPUT_DIR.glob("*_linkedin_data.json"))
    
    report = []
    report.append("# Company & Employee Summary Report\n")
    
    for json_file in sorted(json_files):
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        company_name = data.get("name", "N/A")
        website = data.get("website", "")
        domain = website.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0].strip()
        mx_record = get_mx_provider(domain) if domain else "N/A"
        
        report.append(f"## {company_name} ({domain})")
        report.append(f"**Domain MX**: `{mx_record}`\n")
        
        employees = data.get("employees", [])
        if not employees:
            report.append("> No employees found for this company.\n")
            continue
            
        report.append("| Name | Title | Email | Source |")
        report.append("| :--- | :--- | :--- | :--- |")
        
        for emp in employees:
            name = emp.get("name", "N/A")
            title = emp.get("title") or emp.get("headline") or "N/A"
            email = emp.get("verified_email")
            sources = ", ".join(emp.get("email_sources", []))
            
            email_display = f"**{email}**" if email else "🔴 *Not Validated*"
            source_display = f"`{sources}`" if sources else "N/A"
            
            report.append(f"| {name} | {title} | {email_display} | {source_display} |")
        
        report.append("\n---\n")
    
    with open("final_company_summary.md", "w") as f:
        f.write("\n".join(report))
    
    print("Report generated: final_company_summary.md")

if __name__ == "__main__":
    generate_report()
