# How to Run `browser_enricher.py` Locally

This guide explains how to run the browser-based enrichment script on your local machine to bypass Google's data center IP blocks.

## Prerequisites

1. **Python 3.8+**: Ensure you have Python installed.
2. **Files**: Download the entire `linkedin_scraper` folder contents to your local machine.
    - Key file: `browser_enricher.py`
    - Key file: `failed_enrichment_queue.json`
    - Data files: `*_linkedin_data.json`

## Setup

1. **Install Dependencies**:
    Open a terminal/command prompt in the folder and run:

    ```bash
    pip install playwright aiohttp aiohttp-socks
    ```

2. **Install Playwright Browsers**:

    ```bash
    playwright install chromium
    ```

## Running the Script

1. **Run**:

    ```bash
    python browser_enricher.py
    ```

2. **What Happens**:
    - The script reads `failed_enrichment_queue.json`.
    - It looks for the source JSON files (e.g., `queentransportation_com_linkedin_data.json`) in the **current directory** (it handles the path conversion automatically).
    - It attempts to search Google for each queued profile.
    - If successful, it updates the JSON file and removes the item from the queue.

## Optional: See the Browser (Headless=False)

To debug or solve CAPTCHAs manually:

1. Open `browser_enricher.py`.
2. Find line ~170: `headless=True`.
3. Change it to `headless=False`.
4. Run the script again. You will see the browser window pop up.

## Optional: Proxies

If you have a `working_proxies.txt` file in the same directory, the script will try to use them. For local execution, it's often better to **delete/rename** `working_proxies.txt` so the script uses your direct local connection (which is usually trusted by Google).
