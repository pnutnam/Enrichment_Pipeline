import requests
import sys

PROXY_URL = "http://q17m6i5afhf8iao:eri4eebq4ccg52q@rp.scrapegw.com:6060"

proxies = {
    "http": PROXY_URL,
    "https": PROXY_URL
}

print(f"Testing proxy: {PROXY_URL}")

try:
    print("Attempting to fetch IP via httpbin.org...")
    resp = requests.get("http://httpbin.org/ip", proxies=proxies, timeout=15)
    print(f"Status Code: {resp.status_code}")
    print(f"Response: {resp.text}")
    
    if resp.status_code == 200:
        print("✅ Proxy is working!")
    else:
        print("❌ Proxy returned non-200 status.")

except Exception as e:
    print(f"❌ Proxy Connection Failed: {e}")
