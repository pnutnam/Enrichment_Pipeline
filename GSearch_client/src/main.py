import sys
import argparse
import pandas as pd
from .scraper import google_search

def main():
    parser = argparse.ArgumentParser(description="Google Search Client (Anti-Detection)")
    parser.add_argument("query", help="Search query string")
    parser.add_argument("--num", type=int, default=5, help="Number of results to return")
    parser.add_argument("--output", help="Output CSV file (optional)")
    
    args = parser.parse_args()
    
    print(f"Searching for: {args.query}")
    results = google_search(args.query, num_results=args.num)
    
    if not results:
        print("No results found.")
        return

    # Print to console
    print(f"\nFound {len(results)} results:\n")
    for i, res in enumerate(results):
        print(f"{i+1}. {res['title']}")
        print(f"   Link: {res['link']}")
        print(f"   Snippet: {res['snippet'][:100]}...")
        print("-" * 40)
        
    # Save to CSV if requested
    if args.output:
        df = pd.DataFrame(results)
        df.to_csv(args.output, index=False)
        print(f"\nResults saved to {args.output}")

if __name__ == "__main__":
    main()
