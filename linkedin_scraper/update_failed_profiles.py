
import json
import os

FAILED_MAP_FILE = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper/final_failed_enrichment.json'
RESULTS_FILE = '/home/nate/.gemini/antigravity/scratch/linkedin_scraper/direct_enrichment_results.json'

def main():
    # Load mapping (Url -> Source File)
    with open(FAILED_MAP_FILE, 'r') as f:
        failed_list = json.load(f)
        
    # Map normalized URL to source file path
    # We use the URL as a key. NOTE: The subagent returned results with the URL it navigated to.
    # We should match based on URL.
    url_to_source = {item['url']: item['source_file'] for item in failed_list}
    
    # Load Results
    with open(RESULTS_FILE, 'r') as f:
        results = json.load(f)
        
    extracted_count = 0
    updated_files = set()
    
    for item in results:
        url = item.get('url')
        title = item.get('title')
        location = item.get('location')
        name = item.get('name')
        
        # Determine source file
        source_file = url_to_source.get(url)
        
        # Fallback: fuzzy match URL if exact match failed (e.g. query params)
        if not source_file:
            for f_url, f_path in url_to_source.items():
                if url in f_url or f_url in url:
                    source_file = f_path
                    break
        
        if not source_file:
            print(f"Skipping {name}: Could not find source file for {url}")
            continue
            
        # Update the file
        try:
            with open(source_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            employees = data.get('employees', [])
            modified = False
            
            for emp in employees:
                # Match by URL (best) or Name (fallback)
                if (emp.get('url') and (url in emp['url'] or emp['url'] in url)) or (emp.get('name') == name):
                    if title:
                        emp['title'] = title
                        emp['location'] = location
                        emp['enrichment_source'] = 'direct_login_stage3'
                        print(f"Updated {name} in {os.path.basename(source_file)}")
                        modified = True
                        extracted_count += 1
                        
            if modified:
                with open(source_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                updated_files.add(source_file)
                
        except Exception as e:
            print(f"Error updating {source_file}: {e}")

    print(f"\nSuccessfully enriched {extracted_count} profiles across {len(updated_files)} files.")

if __name__ == "__main__":
    main()
