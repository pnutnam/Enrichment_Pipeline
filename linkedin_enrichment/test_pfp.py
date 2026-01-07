import sys
import os
from pathlib import Path
import json

BASE_DIR = Path('/home/nate/.gemini/antigravity/scratch')
sys.path.append(str(BASE_DIR / 'linkedin_scraper'))

from modules.scraper import LinkedInScraper

scraper = LinkedInScraper()
CONTACTS_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"
targets = [
    ("https://www.linkedin.com/company/valorhomes", "valorhomes.com"),
    ("https://www.linkedin.com/company/edge-homes", "edgehomes.com")
]

for url, domain in targets:
    print(f"Scraping {url}...")
    data = scraper.scrape_company_page(url, search_domain=domain)
    output_filename = f"{domain.replace('.', '_')}_linkedin_data.json"
    output_path = os.path.join(CONTACTS_DIR, output_filename)
    with open(output_path, "w") as f:
        json.dump(data, f, indent=4)
    print(f"Saved to {output_path}")
