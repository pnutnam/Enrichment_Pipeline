#!/usr/bin/env python3
import requests

# Paid residential proxy credentials
username = "q17m6i5afhf8iao"
password = "eri4eebq4ccg52q"
proxy = "rp.scrapegw.com:6060"
proxy_auth = f"{username}:{password}@{proxy}"

proxies = {
    "http": f"http://{proxy_auth}",
    "https": f"http://{proxy_auth}"
}

print("Testing paid residential proxy connection...")
print(f"Proxy: {proxy}")

try:
    # Test 1: IP check
    print("\n[Test 1] Checking IP via ip-api.com...")
    r = requests.get("http://ip-api.com/json", proxies=proxies, timeout=15)
    print(f"Status: {r.status_code}")
    print(f"Response:\n{r.text}")
    
    # Test 2: httpbin
    print("\n[Test 2] Checking IP via httpbin.org...")
    r2 = requests.get("http://httpbin.org/ip", proxies=proxies, timeout=15)
    print(f"Status: {r2.status_code}")
    print(f"Response:\n{r2.text}")
    
    print("\n✅ Proxy connection successful!")
    
except Exception as e:
    print(f"\n❌ Proxy connection failed: {e}")
