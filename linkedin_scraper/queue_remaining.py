
import json
from pathlib import Path

TARGET_FILE = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper/interstatefoamandsupply_com_linkedin_data.json'
QUEUE_FILE = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper/failed_enrichment_queue.json'

def main():
    with open(TARGET_FILE, 'r') as f:
        data = json.load(f)
        
    employees = data.get('employees', [])
    to_queue = []
    
    print(f"Scanning {len(employees)} employees in {TARGET_FILE}...")
    
    for emp in employees:
        name = emp.get('name')
        title = emp.get('title')
        url = emp.get('url')
        company = data.get('name')
        
        # Condition for enrichment: Title is empty OR missing
        if not title or title.strip() == "":
            print(f"Queuing: {name} (Missing Title)")
            to_queue.append({
                "name": name,
                "url": url,
                "company": company,
                "source_file": TARGET_FILE
            })
            
    if to_queue:
        with open(QUEUE_FILE, 'w') as f:
            json.dump(to_queue, f, indent=2)
        print(f"Added {len(to_queue)} profiles to {QUEUE_FILE}")
    else:
        print("No profiles needed enrichment.")

if __name__ == "__main__":
    main()
