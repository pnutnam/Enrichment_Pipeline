import requests
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

def test_search(query):
    key = os.getenv("GOOGLE_API_KEY_1") or os.getenv("GOOGLE_API_KEY")
    cx = os.getenv("GOOGLE_CX_1") or os.getenv("GOOGLE_CX")
    
    if not key or not cx:
        print("Missing API keys")
        return

    url = "https://www.googleapis.com/customsearch/v1"
    params = {
        "key": key,
        "cx": cx,
        "q": query,
        "num": 5
    }
    
    print(f"Testing search for: {query}")
    resp = requests.get(url, params=params)
    print(f"Status: {resp.status_code}")
    if resp.status_code == 200:
        items = resp.json().get("items", [])
        for item in items:
            print(f"Found: {item.get('link')} - {item.get('title')}")
    else:
        print(f"Error: {resp.text}")

if __name__ == "__main__":
    test_search("hickorymechanical.com linkedin")
    test_search("hickorymechanical.com site:linkedin.com/company")
