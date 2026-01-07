import csv
import json
import os
import logging
from modules.matcher import process_target, extract_domain

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

INPUT_FILE = "global_missing_linkedin.csv"
OUTPUT_FILE = "consolidated_results.json"
# LIMIT = 5

def main():
    targets = []
    
    # 1. Read URLs and Account IDs
    try:
        with open(INPUT_FILE, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            # count = 0
            for row in reader:
                # if count >= LIMIT:
                #     break
                
                website = row.get('website', '').strip()
                account_id = row.get('account_id', '').strip()
                
                if website:
                    targets.append({
                        "url": website,
                        "account_id": account_id
                    })
                    # count += 1
                    
        logger.info(f"Loaded {len(targets)} targets.")
        
    except FileNotFoundError:
        logger.error(f"File {INPUT_FILE} not found.")
        return

    # 2. Process targets
    processed_files = []
    # Store mapping of filename -> account_id for consolidation
    file_account_map = {}
    
    for item in targets:
        url = item['url']
        account_id = item['account_id']
        
        logger.info(f"Processing: {url} (Account ID: {account_id})")
        try:
            # process_target creates a file named "{domain}_linkedin_data.json"
            process_target(url)
            
            domain = extract_domain(url)
            safe_name = domain.replace(".", "_") if domain else "search_result"
            filename = f"{safe_name}_linkedin_data.json"
            
            if os.path.exists(filename):
                if filename not in processed_files:
                    processed_files.append(filename)
                file_account_map[filename] = account_id
                
        except Exception as e:
            logger.error(f"Error processing {url}: {e}")

    # 3. Consolidate results
    all_data = []
    for filename in processed_files:
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                # Inject account_id
                if filename in file_account_map:
                    data["account_id"] = file_account_map[filename]
                
                all_data.append(data)
        except Exception as e:
            logger.error(f"Error reading {filename}: {e}")

    # 4. Save consolidated JSON
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, indent=2)
    
    logger.info(f"Successfully saved {len(all_data)} records to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
