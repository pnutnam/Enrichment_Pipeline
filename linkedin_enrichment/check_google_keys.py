import os
import requests
from dotenv import load_dotenv

load_dotenv()

def check_keys():
    for i in range(1, 6):
        key = os.getenv(f"GOOGLE_API_KEY_{i}")
        cx = os.getenv(f"GOOGLE_CX_{i}")
        if not key or not cx:
            print(f"Key {i} missing from .env")
            continue
            
        print(f"Testing Key {i} (...{key[-4:]})...")
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": key,
            "cx": cx,
            "q": "linkedin",
            "num": 1
        }
        try:
            resp = requests.get(url, params=params, timeout=10)
            print(f"  Status: {resp.status_code}")
            if resp.status_code == 200:
                print(f"  Result: {resp.json().get('items', [{}])[0].get('link', 'No item link')}")
            else:
                print(f"  Error: {resp.text}")
        except Exception as e:
            print(f"  Exception: {e}")

if __name__ == "__main__":
    check_keys()
