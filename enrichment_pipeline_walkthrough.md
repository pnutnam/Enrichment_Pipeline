# Enrichment Pipeline Walkthrough

This document maps the 5-step data enrichment pipeline to the specific functions and scripts in the codebase that perform each action.

## Step 1: Get Domains (Root Only)

**Goal**: Acquire root domains from customer data, scraping Instagram bios if a website is missing.

**Script**: `linkedin_enrichment/extract_instagram_urls_browser.py`

| Functionality | Code Reference | Description |
| :--- | :--- | :--- |
| **Instagram Scraping** | `extract_instagram_urls_browser.py` | Uses Selenium to log in to Instagram, visit profile pages, and extract the bio URL. |
| **Link Resolution** | `LinkTreeResolver` class | Resolves intermediate landing pages (Linktree, Lnk.bio, etc.) to the final destination root domain. |
| **URL Cleaning** | `urllib.parse` & custom logic | Scripts typically include logic to `urlparse(url).netloc` and strip `www.` to get the root domain. |

> [!NOTE]
> Initial customer data is typically fetched via SQL extraction scripts (e.g., `extract_multi_accounts.py`), which provide the input for this step.

## Step 2: Scrape Domains

**Goal**: Crawl the identified domains to extract social media links and emails.

**Script**: `root/url_scraper.py`

| Functionality | Function Name | Description |
| :--- | :--- | :--- |
| **Social Crawling** | `get_social_links(soup)` | Parses the HTML to find links matching social domains (Facebook, Twitter, LinkedIn, Instagram, etc.). |
| **Metadata Extraction** | `scrape_url(url)` | Main entry point. Fetches the page, extracts Company Name (from OG tags or Title), Phone Numbers, and calls `get_social_links`. |
| **Execution** | `main()` | Uses `concurrent.futures.ThreadPoolExecutor` to scrape multiple URLs in parallel for speed. |

## Step 3: LinkedIn Company Profile

**Goal**: Discover LinkedIn pages via search and scrape company details.

**Script**: `linkedin_scraper/modules/scraper.py`

| Functionality | Code Reference | Description |
| :--- | :--- | :--- |
| **Indirect Discovery** | `_indirect_get` | **CRITICAL**: Navigates to Google first, searches for "Domain + LinkedIn", and clicks the result to bypass authwalls using the referrer. |
| **Authwall Handling** | `@[\/scraping-insights]` | The authwall is just an overlay. We scrape the underlying HTML for JSON-LD, meta tags, and visible text even if the modal blocks interaction. |
| **Company Scraping** | `scrape_company_page(url)` | Extracts company data (About, Industry, Size, Website) from the public page HTML. |

> [!IMPORTANT]
> **Authwall Insight**: Do not reject pages with authwalls. The HTML often contains the necessary data.

## Step 4: Employee Roles

**Goal**: Identify specific employee roles using Search Engine enrichment (Google/DDG) to avoid profile view limits.

**Script**: `GS_LinkedIn_client/enrich_with_gsearch.py` (Primary) / `enrich_via_search.py`

| Functionality | Code Reference | Description |
| :--- | :--- | :--- |
| **Search Metadata** | `google_search` | Uses Google Custom Search API or DuckDuckGo (via proxies) to find the profile and extract the "Headline" directly from the search result snippet/title. |
| **Strategy** | `enrich_employee_from_search` | Searches for `"Name" + "LinkedIn URL"` to ensure 100% match, then parses the title like "Name - Title \| LinkedIn". |
| **Data Merging** | `enrich_employees_from_json` | Merges the discovered headline back into the original dataset, preserving all existing fields. |

> [!TIP]
> **Priority**: Accessing the profile page directly triggers authwalls. Using search engine metadata (Google API or DDG via proxies) is the reliable, scalable method for getting role titles.

## Step 5: Email Validator

**Goal**: Validate email deliverability via MX records and existing account checks.

**Script**: `root/email_verifier.py`

| Functionality | Function Name | Description |
| :--- | :--- | :--- |
| **MX Check** | `validate_email(email)` | Uses `email-validator` library to check if the domain has valid MX records and is deliverable. |
| **Holehe Validation** | `check_holehe(email)` | Wraps the `holehe` CLI tool to check if the email is registered on 6+ specific platforms (GitHub, Instagram, etc.). |
| **Permutations** | `generate_permutations()` | Generates likely email formats (first.last@domain, first@domain) to test against the validator if the exact email is unknown. |
