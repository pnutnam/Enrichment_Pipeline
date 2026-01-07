# GSearch Client

A robust, anti-detection Google Search client designed to scrape search results using the official Google Custom Search JSON API. It features automatic key rotation to handle rate limits and provides a simple CLI for easy integration.

## Features

- **Anti-Detection**: Uses official APIs to avoid IP bans common with HTML scraping.
- **Key Rotation**: automatically cycles through multiple API keys to handle `429` (Quota Exceeded) errors.
- **Structured Output**: Returns clean JSON data including parsed titles, links, and snippets.
- **Batch Processing**: Includes scripts for processing CSV files.

## Setup

1. **Clone the repository:**

   ```bash
   git clone https://github.com/pnutnam/GSearch_client.git
   cd GSearch_client
   ```

2. **Install Dependencies:**

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Configure API Keys:**

   This tool requires Google Custom Search API credentials.

   - **Get API Key**: [Google Cloud Console](https://console.cloud.google.com/apis/credentials) (Enable "Custom Search API").
   - **Get Search Engine ID (CX)**: [Programmable Search Engine](https://programmablesearchengine.google.com/controlpanel/all) (Create a new engine, select "Search the entire web").

   Create a `.env` file in the root directory (copy from `.env.example`):

   ```bash
   cp .env.example .env
   ```

   Edit `.env` and add your keys:

   ```env
   # Add as many pairs as you have to increase daily quota
   GOOGLE_API_KEY_1=your_api_key_here
   GOOGLE_CX_1=your_search_engine_id_here
   
   GOOGLE_API_KEY_2=another_key_optional
   GOOGLE_CX_2=another_cx_optional
   ```

## Usage

### Command Line Interface

Search continuously for a query:

```bash
python3 -m src.main "site:linkedin.com/in marketing manager london" --num 10 --output results.csv
```

### Batch Processing (CSV)

Process a CSV file of websites to find their LinkedIn profiles (or any other query):

1. **Prepare CSV**: Ensure your input CSV has a column named `website`.
2. **Configure Script**: Edit `batch_process.py` to point to your input CSV path.
3. **Run**:

```bash
python3 batch_process.py
```

The script will:

- Clean the domain (strip protocol/path).
- Search for "{domain} LinkedIn".
- Save results to `batch_results_linkedin.json`.

### Python API

```python
from src.scraper import google_search

results = google_search("Tesla properties", num_results=5)
print(results)
```

## Sample Output

Results are saved in a structured JSON format. Below is an example of the output for a query searching for a company's LinkedIn profile:

**Query:** `www.comomarketing.co LinkedIn`

```json
[
    {
        "query": "www.comomarketing.co LinkedIn",
        "original_website": "https://www.comomarketing.co/marketing-agency-services/",
        "results": [
            {
                "title": "COMO Marketing | LinkedIn",
                "link": "https://www.linkedin.com/company/columbia-marketing-group",
                "snippet": "STRONG COMPANY CULTURE. We take great care in fostering a healthy corporate culture to develop each and every employee personally and professionally..."
            },
            {
                "title": "Join Our Team | Careers at COMO Marketing",
                "link": "https://comomarketing.co/careers/",
                "snippet": "We are a team of authentic, driven, and creative digital marketing professionals..."
            }
        ]
    }
]
```
