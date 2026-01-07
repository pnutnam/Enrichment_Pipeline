
import csv
import requests
from bs4 import BeautifulSoup
import re
import sys
import concurrent.futures

INPUT_FILE = "fresh_start_urls.csv"
OUTPUT_FILE = "url_data.csv"

# Regex for phone numbers (simplified for US/general)
PHONE_REGEX = r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
SOCIAL_DOMAINS = ["facebook.com", "twitter.com", "instagram.com", "linkedin.com", "youtube.com", "tiktok.com", "pinterest.com"]

def get_social_links(soup):
    links = []
    for a in soup.find_all('a', href=True):
        href = a['href'].lower()
        if any(d in href for d in SOCIAL_DOMAINS):
            # Avoid share links
            if "share" not in href and "intent" not in href:
                links.append(a['href'])
    return list(set(links)) # Dedup

def get_phone_number(text):
    matches = re.findall(PHONE_REGEX, text)
    if matches:
        return matches[0] # Return first found
    return "Not Found"

def scrape_url(url):
    print(f"Scraping {url}...")
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        resp = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(resp.text, 'html.parser')

        # Company Name
        # Try OG Site Name first, then Title
        og_name = soup.find("meta", property="og:site_name")
        if og_name and og_name.get("content"):
            company_name = og_name["content"]
        elif soup.title:
            company_name = soup.title.string.strip()
        else:
            company_name = url  # Fallback

        # Phone
        phone = get_phone_number(soup.get_text())

        # Socials
        socials = get_social_links(soup)

        return {
            "URL": url,
            "Company Name": company_name,
            "Phone Number": phone,
            "Social Links": ", ".join(socials),
            "Status": "Success"
        }

    except Exception as e:
        print(f"Failed {url}: {e}")
        return {
            "URL": url,
            "Company Name": "",
            "Phone Number": "",
            "Social Links": "",
            "Status": f"Failed: {str(e)}"
        }

def main():
    urls = []
    with open(INPUT_FILE, 'r') as f:
        urls = [line.strip() for line in f if line.strip()]

    print(f"Loaded {len(urls)} URLs. Starting scraper...")

    results = []
    # Use threads for speed
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        future_to_url = {executor.submit(scrape_url, url): url for url in urls}
        for future in concurrent.futures.as_completed(future_to_url):
            results.append(future.result())

    # Write CSV
    keys = ["URL", "Company Name", "Phone Number", "Social Links", "Status"]
    with open(OUTPUT_FILE, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(results)

    print(f"Done. Saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
