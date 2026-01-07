import sys
import json
from pathlib import Path

# Add paths
SCRAPER_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper')
ENRICHMENT_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_enrichment')
sys.path.append(str(SCRAPER_DIR))
sys.path.append(str(ENRICHMENT_DIR))

from batch_client import LinkedInBatchClient

# Test with a single target that previously failed
test_target = {
    "id": 4701,
    "name": "Zombie Brew Az",
    "website": "https://www.zombiebrewaz.com",
    "email": None,
    "instagram": "zombiebrewaz",
    "linkedin": None
}

OUTPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165_test"

print("Testing improved authwall handling on Zombie Brew Az...")
client = LinkedInBatchClient(account_id=165, output_dir=OUTPUT_DIR)
results = client.process_targets([test_target])

print(f"\nResults: {results}")

# Check the output
output_files = list(Path(OUTPUT_DIR).glob("*.json"))
if output_files:
    print(f"\nGenerated file: {output_files[0]}")
    with open(output_files[0], 'r') as f:
        data = json.load(f)
    print(f"Company name: {data.get('name')}")
    print(f"Company size: {data.get('company_size')}")
    print(f"About: {data.get('about', '')[:100]}...")
    print(f"Employees count: {len(data.get('employees', []))}")
    print(f"Instagram preserved: {data.get('instagram')}")
else:
    print("\nNo files generated - still failing")
