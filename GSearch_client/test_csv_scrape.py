import pandas as pd
import json
import logging
from urllib.parse import urlparse
from src.scraper import google_search

# Setup basic logging to see what's happening
logging.basicConfig(level=logging.INFO)

INPUT_CSV = '/home/nate/.gemini/antigravity/scratch/monumetric_client/customers_needing_linkedin.csv'
OUTPUT_JSON = 'results_test_scrape.json'

def clean_domain(url):
    """
    Strips protocol and path to get the clean domain/subdomain.
    """
    if not url: return ""
    # Ensure scheme exists for urlparse
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
        
    parsed = urlparse(url)
    domain = parsed.netloc
    return domain

def main():
    print(f"Reading CSV from {INPUT_CSV}...")
    df = pd.read_csv(INPUT_CSV)
    
    # Get the first website
    first_row = df.iloc[0]
    raw_website = first_row.get('website', '')
    
    if not raw_website or pd.isna(raw_website):
        print("Error: First row has no website.")
        return

    domain = clean_domain(raw_website)
    query = f"{domain} LinkedIn"
    
    print(f"Original: {raw_website}")
    print(f"Cleaned Domain: {domain}")
    print(f"Search Query: {query}")
    
    # Perform Search
    print("Running Google Search...")
    results = google_search(query, num_results=5) # Get top 5 to represent 'first page'
    
    # Save to JSON
    with open(OUTPUT_JSON, 'w') as f:
        json.dump(results, f, indent=4)
        
    print(f"Saved {len(results)} results to {OUTPUT_JSON}")
    
    # Print for User Validation
    print("\n--- Top Result ---")
    if results:
        top = results[0]
        print(f"Title: {top['title']}")
        print(f"Link: {top['link']}")
        print(f"Snippet: {top['snippet']}")
    else:
        print("No results found.")

if __name__ == "__main__":
    main()
