import sys
import time
from pathlib import Path

# Add paths
SCRAPER_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_scraper')
ENRICHMENT_DIR = Path('/home/nate/.gemini/antigravity/scratch/linkedin_enrichment')
sys.path.append(str(SCRAPER_DIR))
sys.path.append(str(ENRICHMENT_DIR))

from modules.driver_utils import get_driver
from proxy_pool import get_random_proxy

# Test URL - one that hit the authwall
test_url = "https://www.linkedin.com/company/zombie-brew-az"

print(f"Opening {test_url} with proxy...")
proxy = get_random_proxy()
print(f"Using proxy: {proxy}")

driver = get_driver(proxy=proxy)
driver.get(test_url)
time.sleep(5)

# Save screenshot
screenshot_path = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/authwall_debug.png"
driver.save_screenshot(screenshot_path)
print(f"Screenshot saved to: {screenshot_path}")

# Save page source
html_path = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/authwall_debug.html"
with open(html_path, 'w') as f:
    f.write(driver.page_source)
print(f"Page source saved to: {html_path}")

# Check for authwall indicators
page_source = driver.page_source
if "authwall" in driver.current_url:
    print("\n[AUTHWALL DETECTED] - URL contains 'authwall'")
elif "Join LinkedIn" in page_source or "Sign in" in page_source:
    print("\n[POTENTIAL AUTHWALL] - Page contains login prompts")
else:
    print("\n[NO AUTHWALL] - Page appears accessible")

# Check for H2 tags (our debug indicator)
from bs4 import BeautifulSoup
soup = BeautifulSoup(page_source, 'html.parser')
h2s = soup.find_all('h2')
print(f"\nH2 tags found: {len(h2s)}")
for h2 in h2s[:5]:
    print(f"  - {h2.get_text(strip=True)}")

driver.quit()
print("\nDone! Check the screenshot and HTML files.")
