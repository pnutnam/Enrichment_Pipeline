import pandas as pd
import json
import logging
import time
from urllib.parse import urlparse
from src.scraper import google_search

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

INPUT_CSV = '/home/nate/.gemini/antigravity/scratch/monumetric_client/customers_needing_linkedin.csv'
OUTPUT_JSON = 'batch_results_linkedin.json'

def clean_domain(url):
    """
    Strips protocol and path to get the clean domain/subdomain.
    """
    if not url or pd.isna(url): return ""
    
    url = str(url).strip()
    # Ensure scheme exists for urlparse if missing
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
        
    try:
        parsed = urlparse(url)
        domain = parsed.netloc
        return domain
    except Exception:
        return ""

def main():
    print(f"Reading CSV from {INPUT_CSV}...")
    try:
        df = pd.read_csv(INPUT_CSV)
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return
        
    final_data = []
    
    # Filter for rows with websites
    total_rows = len(df)
    print(f"Found {total_rows} rows. Processing...")
    
    for index, row in df.iterrows():
        website = row.get('website', '')
        domain = clean_domain(website)
        
        if not domain:
            logging.warning(f"Row {index+1}: No valid domain found for website: '{website}'")
            continue
            
        query = f"{domain} LinkedIn"
        logging.info(f"[{index+1}/{total_rows}] Searching for: {query}")
        
        try:
            # Perform Search
            results = google_search(query, num_results=3) # Top 3 is usually enough for verification
            
            # Construct Output Object
            output_item = {
                "query": query,
                "original_website": website,
                "results": results
            }
            final_data.append(output_item)
            
            # Rate limiting sleep is handled in scraper, but adding a tiny safety buffer here
            time.sleep(0.5)
            
        except Exception as e:
            logging.error(f"Failed to process {query}: {e}")

    # Save to JSON
    print(f"Saving {len(final_data)} records to {OUTPUT_JSON}...")
    with open(OUTPUT_JSON, 'w') as f:
        json.dump(final_data, f, indent=4)
        
    print("Batch processing complete.")

if __name__ == "__main__":
    main()
