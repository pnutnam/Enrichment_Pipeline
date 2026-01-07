import os
import json
from pathlib import Path

TARGET_DIR = Path("/home/nate/.gemini/antigravity/scratch/linked_in_contacts/account_165")

def fix():
    if not TARGET_DIR.exists(): return
    for f in TARGET_DIR.glob("*.json"):
        try:
            with open(f, 'r') as j:
                data = json.load(j)
            if data.get("account_id") != 165:
                print(f"Fixing {f.name} (was {data.get('account_id')})")
                data["account_id"] = 165
                with open(f, 'w') as j:
                    json.dump(data, j, indent=4)
        except Exception as e:
            print(f"Error fixing {f.name}: {e}")

if __name__ == "__main__":
    fix()
