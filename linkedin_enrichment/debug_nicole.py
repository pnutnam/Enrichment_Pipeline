import logging
from ddg_search import ddg_search
import json

logging.basicConfig(level=logging.INFO)

query = "\"Nicole Van Vuuren\" https://au.linkedin.com/in/nicole-van-vuuren-05a104223"
results = ddg_search(query, limit=1)
if not results:
    query = "Nicole Van Vuuren https://au.linkedin.com/in/nicole-van-vuuren-05a104223"
    results = ddg_search(query, limit=1)

print(json.dumps(results, indent=2))
