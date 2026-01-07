# LinkedIn Enrichment Pipeline

This repository contains a comprehensive pipeline for enriching customer data using LinkedIn and other sources.

## Pipeline Overview

1. **Domain Scraping** (`url_scraper.py`): Crawls websites to find social media links.
2. **LinkedIn Scraping** (`linkedin_scraper/`): Discovers and scrapes Company Pages.
3. **Role Enrichment** (`GSearch_client/`): Enrich employee profiles using Google Search.
4. **Email Verification** (`email_verifier.py`): Validates emails using MX records and `holehe`.
5. **Instagram scraping** (`linkedin_enrichment/extract_instagram_urls_browser.py`): Resolves bio links.

## Setup

1. **Install Dependencies**:

    ```bash
    pip install -r linkedin_scraper/requirements.txt
    pip install -r GSearch_client/requirements.txt
    # check specific scripts for other deps (selenium, requests, bs4)
    ```

2. **Environment Variables**:
    - Copy `linkedin_enrichment/.env.example` to `linkedin_enrichment/.env` and fill in your Google Custom Search API keys.
    - Copy `GSearch_client/.env.example` to `GSearch_client/.env` and fill in your keys.

## Usage

Refer to `enrichment_pipeline_walkthrough.md` (if included) or inspect individual scripts for usage.

- `python url_scraper.py`
- `python email_verifier.py`
