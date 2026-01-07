import sys
from pathlib import Path
import logging

BASE_DIR = Path('/home/nate/.gemini/antigravity/scratch')
SCRAPER_PATH = BASE_DIR / "linkedin_scraper"
if str(SCRAPER_PATH) not in sys.path:
    sys.path.append(str(SCRAPER_PATH))

from modules.scraper import LinkedInScraper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test():
    scraper = LinkedInScraper()
    url = "https://www.linkedin.com/company/nima-national-institute-of-medical-aesthetics"
    logger.info(f"Test scraping: {url}")
    try:
        data = scraper.scrape_company_page(url, search_domain="nimaspa.com")
        logger.info(f"Data found: {data.get('name')}")
        logger.info(f"Website: {data.get('website')}")
        logger.info(f"Employees: {len(data.get('employees', []))}")
    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)

if __name__ == "__main__":
    test()
