# LinkedIn Enrichment & Email Verification Pipeline

This project provides a robust, bandwidth-optimized pipeline for discovering LinkedIn company profiles, enriching employee data, and verifying professional emails using OSINT techniques.

## Features

- **LinkedIn Discovery**: Multi-stage discovery using DuckDuckGo HTML (browser-first) and Google Custom Search API.
- **Employee Enrichment**: Extracts job titles, experience, and locations from search snippets with strict URL matching.
- **Bandwidth-Optimized Email Verification**:
  - **Sequential Probing**: Checks high-yield sites (Office 365, Amazon, WordPress) before full scans.
  - **MX Record Logic**: Identifies providers (Google vs. Outlook) and **skips domains without MX records**, flagging them as "not set up for email."
  - **Learning Permutations**: Any successful permutation (e.g., `first.last`) is learned and prioritized globally for all future employees.
- **Data Integration**: Automatically merges verified emails and OSINT sources back into the company JSON data files.

## Project Structure

- `linkedin_scraper/`: Core scraping and enrichment logic.
  - `linkedin_profile_enricher.py`: Enriches employee profiles from search results.
- `linkedin_enrichment/`: Utility scripts and queue management.
  - `update_emails_in_json.py`: Merges verification results into JSON files.
  - `ddg_search.py`: DuckDuckGo HTML search integration.
- `holehe_repo/`: Email verification engine (Holehe) and optimization layers.
  - `batch_verify_emails.py`: Staged, bandwidth-saving batch verification.
  - `holehe/`: Modified Holehe core with proxy and site-selection support.

## Usage

1. **Enrich Profiles**:

   ```bash
   python3 linkedin_scraper/linkedin_profile_enricher.py scratch/linked_in_contacts/
   ```

2. **Batch Verify Emails**:

   ```bash
   python3 holehe_repo/batch_verify_emails.py
   ```

3. **Update Records**:

   ```bash
   python3 linkedin_enrichment/update_emails_in_json.py
   ```

## Output

Final enriched data is stored in `scratch/linked_in_contacts/*_linkedin_data.json`.
A summary report is generated at `holehe_repo/results/final_verified_emails.csv`.
