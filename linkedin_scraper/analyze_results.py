
import json
import glob
from pathlib import Path

BASE_DIR = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper'

def main():
    files = glob.glob(f"{BASE_DIR}/**/*_linkedin_data.json", recursive=True)
    
    total_profiles = 0
    with_titles = 0
    missing_titles = 0
    
    print(f"Analyzing {len(files)} files...\n")
    
    missing_list = []
    
    for file_path in files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            employees = data.get('employees', [])
            company_name = data.get('name', 'Unknown')
            
            for emp in employees:
                total_profiles += 1
                name = emp.get('name', 'Unknown')
                title = emp.get('title')
                
                # Check for Brian Hood specifically
                if "Brian Hood" in name:
                    print(f"DEBUG: Found Brian Hood in {Path(file_path).name}. Title: '{title}'")
                
                if title and title.strip():
                    with_titles += 1
                else:
                    missing_titles += 1
                    missing_list.append(f"{name} ({company_name})")
                    
        except Exception as e:
            print(f"Error reading {file_path}: {e}")

    print("-" * 30)
    print(f"Total Profiles: {total_profiles}")
    print(f"Profiles with Titles: {with_titles} ({(with_titles/total_profiles)*100:.1f}%)")
    print(f"Profiles Missing Titles: {missing_titles}")
    print("-" * 30)
    
    if missing_list:
        print("\nProfiles still missing titles:")
        for m in missing_list:
            print(f"- {m}")
            
        # Save detailed failures to JSON
        failed_data = []
        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                employees = data.get('employees', [])
                company = data.get('name', 'Unknown')
                
                for emp in employees:
                    title = emp.get('title')
                    if not title or not title.strip():
                        failed_data.append({
                            "name": emp.get('name'),
                            "url": emp.get('url'),
                            "company": company,
                            "source_file": str(file_path)
                        })
            except: pass
            
        OUT_FILE = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper/final_failed_enrichment.json'
        with open(OUT_FILE, 'w') as f:
            json.dump(failed_data, f, indent=2, ensure_ascii=False)
        print(f"\nSaved {len(failed_data)} failed profiles to {OUT_FILE}")
            
    else:
        print("\nAll profiles have titles!")

if __name__ == "__main__":
    main()
