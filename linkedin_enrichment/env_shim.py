import os
from dotenv import load_dotenv

def setup_env():
    # Load .env from the current project directory
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    load_dotenv(dotenv_path=env_path)
    
    # Map GOOGLE_API_KEY to SEARCH_KEY for compatibility with linkedin_scraper
    for i in range(1, 6):
        key = os.getenv(f"GOOGLE_API_KEY_{i}")
        cx = os.getenv(f"GOOGLE_CX_{i}")
        if key:
            os.environ[f"SEARCH_KEY_{i}"] = key
        if cx:
            os.environ[f"SEARCH_CX_{i}"] = cx
            
    # Also map un-numbered if they exist
    if os.getenv("GOOGLE_API_KEY"):
        os.environ["SEARCH_KEY"] = os.getenv("GOOGLE_API_KEY")
    if os.getenv("GOOGLE_CX"):
        os.environ["SEARCH_CX"] = os.getenv("GOOGLE_CX")
