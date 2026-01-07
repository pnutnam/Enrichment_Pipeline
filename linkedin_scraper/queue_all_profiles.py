
import json
import glob
from pathlib import Path

BASE_DIR = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper'
QUEUE_FILE = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper/failed_enrichment_queue.json'

def main():
    # Find all json files
    # pattern: *_linkedin_data.json recursively?
    # User said "all the json files". Let's stick to the base dir logic from find_by_name mostly,
    # but handle the subdirectories if find_by_name returned them.
    # find_by_name returned relative paths like "samples/comomarketing...".
    
    # We will use glob relative to BASE_DIR
    files = glob.glob(f"{BASE_DIR}/**/*_linkedin_data.json", recursive=True)
    
    to_queue = []
    total_profiles = 0
    
    print(f"Found {len(files)} JSON files.")
    
    for file_path in files:
        file_path = Path(file_path)
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            employees = data.get('employees', [])
            company = data.get('name', 'Unknown')
            
            # Queue ALL employees
            for emp in employees:
                name = emp.get('name')
                url = emp.get('url')
                
                if name and url:
                    to_queue.append({
                        "name": name,
                        "url": url,
                        "company": company,
                        "source_file": str(file_path)
                    })
                    total_profiles += 1
                    
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            
    # Overwrite queue with ALL profiles
    with open(QUEUE_FILE, 'w', encoding='utf-8') as f:
        json.dump(to_queue, f, indent=2, ensure_ascii=False)
        
    print(f"Queue populated with {total_profiles} profiles from {len(files)} files.")
    print(f"Saved to {QUEUE_FILE}")

if __name__ == "__main__":
    main()
