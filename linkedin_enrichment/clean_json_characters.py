import json
import os
from pathlib import Path

CONTACTS_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"

def clean_json_files():
    files = list(Path(CONTACTS_DIR).glob("*_linkedin_data.json"))
    for f_path in files:
        print(f"[*] Cleaning {f_path.name}...")
        with open(f_path, "r", encoding='utf-8') as f:
            data = json.load(f)
        
        # Recursive cleaning of strings
        def clean_obj(obj):
            if isinstance(obj, str):
                return obj.replace("\u00b7", " ").strip()
            if isinstance(obj, dict):
                return {k: clean_obj(v) for k, v in obj.items()}
            if isinstance(obj, list):
                return [clean_obj(i) for i in obj]
            return obj

        cleaned_data = clean_obj(data)
        
        with open(f_path, "w", encoding='utf-8') as f:
            json.dump(cleaned_data, f, indent=4, ensure_ascii=False)
        print(f"    [DONE]")

if __name__ == "__main__":
    clean_json_files()
