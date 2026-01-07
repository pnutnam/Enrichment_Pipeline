import random
import os

PROXY_FILE = "/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/proxyscrape_premium_http_proxies.txt"

def get_proxies():
    if not os.path.exists(PROXY_FILE):
        return []
    with open(PROXY_FILE, "r") as f:
        return [line.strip() for line in f if line.strip()]

def get_random_proxy():
    proxies = get_proxies()
    if not proxies:
        return None
    return random.choice(proxies)

def get_proxy_dict():
    proxy = get_random_proxy()
    if not proxy:
        return None
    return {
        "http": f"http://{proxy}",
        "https": f"http://{proxy}"
    }
