import logging
import json
import time
import random
import os
from pathlib import Path
from typing import List, Dict, Any, Optional

from modules.driver_utils import get_driver
try:
    from proxy_pool import get_random_proxy
except ImportError:
    # Fallback if not in path
    import sys
    sys.path.append("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
    from proxy_pool import get_random_proxy

from modules.scraper import LinkedInScraper
from modules.search import search_linkedin_urls, search_linkedin_by_name
from modules.resolver import DomainResolver
from ddg_search import ddg_search
from env_shim import setup_env

logger = logging.getLogger(__name__)

class LinkedInBatchClient:
    """Unified client for batch LinkedIn enrichment tracking success from Account 219/165."""
    
    def __init__(self, account_id: int, output_dir: str):
        setup_env()
        self.account_id = account_id
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.scraper = LinkedInScraper()
        self.resolver = DomainResolver()
        self.driver = None

    def _get_driver(self):
        if not self.driver:
            proxy = get_random_proxy()
            if proxy:
                logger.info(f"Using proxy for browser: {proxy}")
            self.driver = self.scraper._get_driver(proxy=proxy)
        return self.driver

    def restart_driver(self):
        logger.info("Restarting browser driver...")
        if self.driver:
            try: self.driver.quit()
            except: pass
        proxy = get_random_proxy()
        if proxy:
            logger.info(f"Using NEW proxy for browser restart: {proxy}")
        self.driver = self.scraper._get_driver(proxy=proxy)

    def process_targets(self, targets: List[Dict[str, Any]], limit: Optional[int] = None):
        """
        Process a list of targets. 
        Each target should have 'id', 'name', and 'website'.
        """
        if limit:
            targets = targets[:limit]
            
        logger.info(f"Starting batch for Account {self.account_id} with {len(targets)} targets.")
        
        results = {
            "processed": 0,
            "found": 0,
            "matches": 0
        }

        try:
            driver = self._get_driver()
            
            for target in targets:
                results["processed"] += 1
                customer_id = target.get('id')
                name = target.get('name')
                orig_website = target.get('website')
                
                logger.info(f"--- [{results['processed']}/{len(targets)}] {name} (ID: {customer_id}) ---")
                
                # 1. Resolve Website
                resolved_website = self.resolver.resolve(orig_website)
                domain = self.resolver.normalize_domain(resolved_website)
                
                # 2. Discovery
                linkedin_url = self._discover(domain, name)
                if not linkedin_url:
                    logger.warning(f"   -> No LinkedIn URL found.")
                    continue

                # 3. Scrape
                # CRITICAL: Do NOT pass external driver to scraper
                # Let scraper create its own internal driver for proper indirect navigation
                # External drivers bypass indirect navigation and hit authwall
                try:
                    data = self._scrape(linkedin_url, domain, driver=None)
                    if not data:
                        # Retry once
                        data = self._scrape(linkedin_url, domain, driver=None)
                    
                    # CRITICAL: Save data even without employees
                    # Per SCRAPING_INSIGHTS.md: Authwall doesn't block company-level data
                    # We can still extract: name, description, size, location, industry, etc.
                    if data:
                        # 4. Verify & Save
                        scraped_site = data.get('website')
                        is_match = self._verify(resolved_website, scraped_site)
                        
                        # Merge source data + metadata injection
                        # We use the full target dict as base to preserve all fields (email, instagram, etc.)
                        final_data = target.copy()
                        final_data.update(data)
                        
                        final_data['customer_id'] = customer_id
                        final_data['account_id'] = self.account_id
                        final_data['original_website'] = orig_website
                        final_data['resolved_website'] = resolved_website
                        final_data['is_match'] = is_match
                        final_data['enrichment_timestamp'] = time.strftime("%Y-%m-%d %H:%M:%S")
                        
                        results["found"] += 1
                        if is_match: results["matches"] += 1
                        
                        # ALWAYS save, even if employees list is empty
                        # This preserves company-level data for QA and future use
                        self._save(final_data, domain, customer_id)
                        
                        has_employees = bool(data.get('employees'))
                        logger.info(f"   -> Success! Match: {is_match}, Employees: {has_employees}")
                    else:
                        logger.warning(f"   -> No data returned from scraper for {linkedin_url}")

                except Exception as e:
                    logger.error(f"   -> Scrape Error: {e}")
                    if "Connection refused" in str(e) or "session" in str(e).lower():
                        self.restart_driver()
                        driver = self.driver

                time.sleep(random.uniform(1, 3))

        finally:
            if self.driver:
                try: self.driver.quit()
                except: pass
                
        return results

    def _discover(self, domain: str, name: str) -> Optional[str]:
        # 1. Clean Domain
        clean_domain = domain
        if domain:
            clean_domain = domain.lower().replace("https://", "").replace("http://", "").split("/")[0]
            if clean_domain.startswith("www."): clean_domain = clean_domain[4:]
        
        # 2. Try DDG FIRST (Free, no quota limits)
        try:
            query = clean_domain if (clean_domain and clean_domain not in self.resolver.GENERIC_DOMAINS) else name
            if query and query != "N/A":
                ddg_res = ddg_search(query, limit=3)
                for res in ddg_res:
                    if "/company/" in res['url']: return res['url']
        except: pass

        # 3. Fallback to Google API (Domain) - only if DDG failed
        if clean_domain and clean_domain not in self.resolver.GENERIC_DOMAINS:
            try:
                urls = search_linkedin_urls(clean_domain, limit=3)
                for u in urls:
                    if "/company/" in u: return u
            except: pass

        # 4. Fallback to Google API (Name) - last resort
        if name and name != "N/A":
            try:
                urls = search_linkedin_by_name(name, limit=3)
                for u in urls:
                    if "/company/" in u: return u
            except: pass
        
        return None

    def _scrape(self, url: str, domain: str, driver) -> Optional[Dict[str, Any]]:
        data = self.scraper.scrape_company_page(url, search_domain=domain, driver=driver)
        # Accept data if we have a name OR any other meaningful company info (even with authwall)
        if not data:
            return None
        if data.get('name') or data.get('about') or data.get('company_size'):
            return data
        return None

    def _verify(self, target_site: str, scraped_site: str) -> bool:
        if not scraped_site: return False
        t = self.resolver.normalize_domain(target_site)
        s = self.resolver.normalize_domain(scraped_site)
        return t == s or t in s or s in t

    def _save(self, data: Dict[str, Any], domain: str, customer_id: Any):
        """Save scraped data to JSON file with format: {domain}_{customer_id}.json"""
        safe_name = domain.replace('.', '_').replace('/', '_') if domain else f"unknown"
        filename = f"{safe_name}_{customer_id}.json"
        filepath = Path(self.output_dir) / filename
        
        # Ensure output directory exists
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, "w", encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
        
        logger.info(f"   -> Saved to: {filepath.name}")
