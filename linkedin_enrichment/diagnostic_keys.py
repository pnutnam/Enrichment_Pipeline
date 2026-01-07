#!/usr/bin/env python3
import requests
import os
import sys
from pathlib import Path

# Add enrichment path for setup_env and credentials
sys.path.append("/home/nate/.gemini/antigravity/scratch/linkedin_enrichment")
from env_shim import setup_env

# Add scraper path for credentials
sys.path.append("/home/nate/.gemini/antigravity/scratch/linkedin_scraper")
from modules.credentials import get_search_pool

def test_keys():
    setup_env()
    pool = get_search_pool()
    query = "site:linkedin.com/company Google"
    
    print(f"Testing {len(pool)} keys...")
    print("-" * 60)
    
    for creds in pool:
        api_key = creds["key"]
        cx = creds["cx"]
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": api_key,
            "cx": cx,
            "q": query,
            "num": 1
        }
        
        try:
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code == 200:
                print(f"Key ...{api_key[-4:]}: ✅ VALID (200 OK)")
            elif resp.status_code == 403:
                error_msg = resp.json().get("error", {}).get("message", "Quota Exceeded")
                print(f"Key ...{api_key[-4:]}: ❌ CAP EXCEEDED (403: {error_msg})")
            elif resp.status_code == 400:
                error_msg = resp.json().get("error", {}).get("message", "Bad Request")
                print(f"Key ...{api_key[-4:]}: ❌ EXPIRED/INVALID (400: {error_msg})")
            else:
                print(f"Key ...{api_key[-4:]}: ❓ UNKNOWN ERROR {resp.status_code}: {resp.text}")
        except Exception as e:
            print(f"Key ...{api_key[-4:]}: 💥 EXCEPTION: {e}")

if __name__ == "__main__":
    test_keys()
