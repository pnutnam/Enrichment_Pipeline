import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

# Project Base Path
BASE_DIR = Path(__file__).resolve().parent.parent

# Scraping Settings
REQUEST_TIMEOUT = 10  # Seconds
MIN_DELAY = 1         # Seconds
MAX_DELAY = 3         # Seconds
MAX_RETRIES = 3       # Max retries for failed requests

# Google Custom Search API Settings
# Dynamically load pairs of (API_KEY, CX) from environment variables
# Format: GOOGLE_API_KEY_1, GOOGLE_CX_1, GOOGLE_API_KEY_2, GOOGLE_CX_2, etc.
GOOGLE_SEARCH_CREDENTIALS = []

i = 1
while True:
    key = os.getenv(f"GOOGLE_API_KEY_{i}")
    cx = os.getenv(f"GOOGLE_CX_{i}")
    
    if not key or not cx:
        break
        
    GOOGLE_SEARCH_CREDENTIALS.append({"key": key, "cx": cx})
    i += 1

# If no keys found via numbered convention, check for single default keys
if not GOOGLE_SEARCH_CREDENTIALS:
    default_key = os.getenv("GOOGLE_API_KEY")
    default_cx = os.getenv("GOOGLE_CX")
    if default_key and default_cx:
        GOOGLE_SEARCH_CREDENTIALS.append({"key": default_key, "cx": default_cx})

# Backup User Agent
BACKUP_USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
