import sys
from pathlib import Path
from bs4 import BeautifulSoup
import re
import time

BASE_DIR = Path('/home/nate/.gemini/antigravity/scratch')
sys.path.append(str(BASE_DIR / 'linkedin_scraper'))
sys.path.append(str(BASE_DIR / 'linkedin_enrichment'))

from modules.driver_utils import get_driver
from proxy_pool import get_random_proxy

def debug_page(url):
    proxy = get_random_proxy()
    driver = get_driver(proxy=proxy)
    try:
        driver.get(url)
        time.sleep(5)
        html = driver.page_source
        soup = BeautifulSoup(html, 'html.parser')
        
        # Save for manual inspection if needed
        with open("debug_linkedin.html", "w") as f:
            f.write(html)
            
        print(f"URL: {url}")
        
        def get_detail(label_pattern):
            all_dts = soup.find_all('dt')
            for dt in all_dts:
                text = dt.get_text(strip=True)
                if re.search(label_pattern, text, re.IGNORECASE):
                    dd = dt.find_next_sibling('dd')
                    if dd: return dd.get_text(strip=True)
            return None

        scraped_site = get_detail(r"Website")
        print(f"Direct Website Search: {scraped_site}")
        
        # Look for the 'Visit company website' button or external link
        site_link = soup.find('a', href=True, attrs={'aria-label': re.compile(r'Visit company website|External link', re.IGNORECASE)})
        if site_link:
            print(f"Found via aria-label: {site_link.get('href')}")
            
        # Also look for any link that looks like a website in the 'About' section
        about_div = soup.find('div', class_='about-us') # Standard class sometimes
        if not about_div:
            about_div = soup.find('section', class_=re.compile(r'about', re.IGNORECASE))
            
        if about_div:
            print("Found About section, searching for links...")
            links = about_div.find_all('a', href=True)
            for l in links:
                print(f"  Link in About: {l.get('href')}")

    finally:
        driver.quit()

if __name__ == "__main__":
    debug_page("https://www.linkedin.com/company/valorhomes")
