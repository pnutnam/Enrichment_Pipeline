# LinkedIn Scraping - Critical Insights & Lessons Learned

## CRITICAL: Authwall Does NOT Block Data Extraction

**KEY INSIGHT**: LinkedIn's authwall modal is just a visual overlay. The underlying page HTML still contains valuable company data that can be scraped, including:

- Company name
- Description/About
- Company size (e.g., "2-10 employees")
- Location/Headquarters
- Industry
- Founded date
- Logo URL
- Website link
- Structured JSON-LD data in `<script type="application/ld+json">` tags

## CRITICAL: Use Indirect Navigation via Google Search

**KEY INSIGHT**: Navigating to LinkedIn pages via Google search significantly reduces authwall blocking compared to direct navigation.

**The Technique:**

1. Navigate to `https://www.google.com`
2. Search for the company/domain + "linkedin"
3. Click the LinkedIn result from Google's search results
4. This referrer from Google often bypasses the authwall

**Implementation:**

- The `_indirect_get` method in `scraper.py` implements this
- **CRITICAL**: Scraper must create its own internal driver for indirect navigation to work
- DO NOT pass external drivers to `scrape_company_page()` - let it create its own
- External drivers bypass indirect navigation and hit authwall directly
- The `batch_client.py` should call `scraper.scrape_company_page(url, domain, driver=None)`

### What the Authwall Actually Does

The authwall is a modal that appears OVER the content, but it does NOT:

- Remove the HTML from the page
- Block access to company information
- Prevent extraction of basic company details

### What IS Blocked by Authwall

- Individual employee profiles (the "Employees at X" section)
- Full "About" section expansion
- Some interactive elements

### Implementation Impact

**DO NOT** reject pages just because:

- No H2 tag says "Employees at [Company]"
- A login modal is visible
- The URL contains "authwall"

**DO** extract and save:

- Any company-level data found in the HTML
- Structured data from JSON-LD scripts
- Basic company information from meta tags and visible text

### Code Pattern

```python
# WRONG - Too strict
if not data.get('employees'):
    return None  # Rejects valuable company data!

# RIGHT - Accept company data even without employees
if data.get('name') or data.get('about') or data.get('company_size'):
    return data  # Saves what we CAN get
```

## Other Critical Lessons

### 1. Proxy Rotation is Essential

- Use different proxies for each browser session
- Rotate on driver restarts
- Premium proxies (ProxyScrape) work better than free ones

### 1.5. Email Validation Uses HOLEHE-LITE ONLY

**CRITICAL**: Email validation MUST use holehe-lite (6 platforms only), NOT the full holehe tool (123+ platforms).

**Paid Residential Proxy Configuration**:

```python
# DO NOT use free proxy pool for email validation
# Use paid residential proxy service instead:
PROXY_USERNAME = "q17m6i5afhf8iao"
PROXY_PASSWORD = "eri4eebq4ccg52q"
PROXY_HOST = "rp.scrapegw.com:6060"

# Session-based rotation for parallel processing
def get_proxy_with_session(session_id):
    proxy_auth = f"{PROXY_USERNAME}-session-{session_id}:{PROXY_PASSWORD}@{PROXY_HOST}"
    return f"http://{proxy_auth}"
```

**HOLEHE-LITE: The 6 Approved Platforms**:

> [!CAUTION]
> **NEVER call holehe without specifying sites** - `sites=None` triggers ALL 123+ modules and wastes massive bandwidth (Instagram alone = 2GB per run).

**ALWAYS use these exact 6 platforms**:

```python
# CORRECT - holehe-lite's 6 platforms ONLY
HOLEHE_LITE_SITES = "office365,amazon,hubspot,eventbrite,zoho,wordpress"

# Use in all holehe calls
run_holehe(email, sites=HOLEHE_LITE_SITES)
```

**The 6 Platforms Explained**:

1. **office365** - Microsoft/Office365 (highest business email hit rate)
2. **amazon** - Amazon accounts (common for business)
3. **hubspot** - CRM platform (business-focused)
4. **eventbrite** - Event management (business events)
5. **zoho** - Business productivity suite
6. **wordpress** - Website/blog platform

**Verification Priority Order**:

1. Check Office365 first (if MX indicates Microsoft)
2. Check remaining lite-5 platforms
3. **NEVER** fall back to full scan (`sites=None`)

**Platforms to NEVER Check** (bandwidth hogs):

- ❌ Instagram (2GB per run, `frequent_rate_limit=True`)
- ❌ Facebook, Twitter, Pinterest (consumer platforms)
- ❌ All 117+ other modules in full holehe

**Key Features**:

- **Session IDs**: Each parallel process gets unique session for IP isolation
- **Auto-Rotation**: Residential proxy rotates IPs automatically per request
- **Rate-Limit Detection**: Monitor holehe stderr for connection errors, HTTP 429/403
- **Smart Switching**: Rotate session ID when rate limiting detected
- **Speed**: <2 seconds per email (vs 30s+ for full holehe)

**Error Indicators for Rotation**:

- "connection refused", "connection reset"
- "connection timed out", "read timed out"
- HTTP 429, 403
- "max retries exceeded"

**Implementation**: See `batch_email_validator_smart_rotation.py`

**Repository**: `/home/nate/.gemini/antigravity/scratch/holehe_repo` (this IS holehe-lite)

### 2. Google API Key Rotation

- Multiple keys needed due to rate limits
- One expired key (qxEs) should be removed from rotation
- DDG search is a reliable fallback

### 3. Data Preservation

- ALWAYS merge source data (email, instagram, etc.) into final output
- Use `target.copy()` then `update(scraped_data)` pattern
- Inject metadata: customer_id, account_id, timestamps

### 4. Modal Dismissal

- Dismissing modals CAN help but isn't always necessary
- Data is accessible even if modal remains
- Focus on extracting what's available, not perfect page state

### 5. Discovery Methods for LinkedIn Profiles

**CRITICAL**: For LinkedIn profile/company page discovery, we ONLY use:

- Google Custom Search API (with rotation)
- DuckDuckGo HTML search (with proxies)

**DO NOT** attempt to:

- Navigate directly to LinkedIn and search internally
- Use LinkedIn's internal search API
- Scrape LinkedIn's search results page

The discovery flow should always be: External search → Direct navigation to discovered URL

### 6. Service/Spam Email Domain Filtering

**CRITICAL**: Many customer email addresses are from service subscriptions, not real businesses. These MUST be filtered out before enrichment.

**Filter Script**: `service_domain_filter.py`

**Categories to Filter**:

- **Email Providers**: Gmail, Yahoo, Hotmail, Outlook, AOL, iCloud
- **Social Platforms**: LinkedIn, Facebook, Instagram, Twitter/X, TikTok
- **Collaboration Tools**: Asana, ClickUp, Miro, Slack, Zoom, Teams
- **E-commerce**: Shopify, Amazon, Stripe, Square, PayPal
- **Freelance Platforms**: Upwork, Fiverr, Freelancer
- **Marketing Services**: Mailchimp, Substack, Beehiiv, Kajabi, HubSpot
- **Design Platforms**: Dribbble, Behance, Adobe, Canva, Figma
- **Learning Platforms**: Skillshare, Udemy, Coursera
- **Finance**: Chase, Intuit, QuickBooks, TurboTax
- **Media**: YouTube, Audible, Spotify, Loom, Descript
- **Misc Services**: Trustpilot, Circle.so, Notion, Airtable, Zapier

**Pattern Matching**:
Also filter emails containing:

- `mail.`, `email.`, `e.`, `noreply`, `no-reply`, `donotreply`
- `notifications`, `updates.`, `news.`, `newsletter.`, `marketing.`
- `team@`, `hello@`, `support@`, `info@`

**Implementation**:

```python
from service_domain_filter import is_service_domain

def extract_domain_from_email(email):
    if not email or '@' not in email:
        return None
    
    # Filter out service/spam domains
    if is_service_domain(email):
        return None
    
    domain = email.split('@')[1].lower()
    return domain
```

**Impact**: Reduces false positives by ~30-40% (e.g., 200 → 135 valid domains)

## Reference Files

- Scraper logic: `/home/nate/.gemini/antigravity/scratch/linkedin_scraper/modules/scraper.py`
- Batch client: `/home/nate/.gemini/antigravity/scratch/linkedin_scraper/batch_client.py`
- Proxy pool: `/home/nate/.gemini/antigravity/scratch/linkedin_enrichment/proxy_pool.py`

## Last Updated

2025-12-30 - After Account 165 enrichment batch

## Multi-Account Data Extraction & Enrichment Workflow

### Step 1: Extract Customer Data from PostgreSQL

**Script**: `extract_multi_accounts.py`

**Database Connection**:

```python
DB_URL = "postgresql://ueemr8ld2rv7jl:pbd758327b7bcfbf2eb04abaf31f6ef6fe52f44b274d267927767b0e0ea3b359b@ec2-34-201-142-49.compute-1.amazonaws.com:5432/dcqh91qqh57r0v"
```

**Key Query Pattern**:

```sql
-- Get base customer data
SELECT uc.id, uc.first_name, uc.last_name, uc.company, uc.website, uc.email
FROM "public"."user_accountcustomerrelationship" uacr
JOIN "public"."user_customer" uc ON uacr.customer_id = uc.id
WHERE uacr.account_id = %s

-- Get ALL platform users (Instagram, LinkedIn, Facebook, X, etc.)
SELECT ucpr.customer_id, upu.platform, upu.username
FROM "public"."user_customerplatformuserrelationship" ucpr
JOIN "public"."user_platformuser" upu ON ucpr.platform_user_id = upu.id
WHERE ucpr.customer_id = ANY(%s)
```

**CRITICAL**:

- Use `upu.username` NOT `upu.url` (column doesn't exist)
- Fetch ALL platforms dynamically - don't hardcode platform names
- Filter out `None` platforms before sorting: `all_platforms = {p for p in all_platforms if p is not None}`

**Output Format**:

```json
{
  "total": 83,
  "with_website": 18,
  "with_email": 2,
  "with_instagram": 83,
  "with_linkedin": 2,
  "details": [
    {
      "id": 4704,
      "name": "Lost Burro",
      "website": "https://lostburroaz.com",
      "email": "lostburroaz@gmail.com",
      "instagram": "lost_burro_az",
      "linkedin": null,
      "facebook": "lostburroaz"
    }
  ]
}
```

**To Extract Multiple Accounts**:

```bash
# Edit ACCOUNTS list in extract_multi_accounts.py
ACCOUNTS = [191, 172, 170, 164, 159, 153, 151, 142]

# Run extraction
python extract_multi_accounts.py
```

**Output Files**:

- `account_XXX_data.json` - Full customer data with all platforms
- `account_extraction_summary.json` - Summary statistics

### Step 1.6: Extract Instagram Bio URLs (Browser-Based)

**Run AFTER preprocessing but BEFORE enrichment**

**Script**: `extract_instagram_urls_browser.py`

**Purpose**: Scrape Instagram bios for customers without websites to find URLs. Handles Linktree, Beacons, and other landing page providers by resolving them to the root domain.

**CRITICAL INSIGHT**: Instagram's API (via `instaloader`) is heavily rate-limited and will return `401 Unauthorized` errors. **You MUST use browser-based scraping with Selenium instead.**

**Key Requirements**:

1. **Login Required**: Instagram blocks profile viewing without authentication
2. **Browser-Based**: Use Selenium with `get_driver()` from `driver_utils`
3. **Correct Selector**: Bio links use `a[href*="l.instagram.com"]` selector
4. **URL Extraction**: Parse the `u` parameter from Instagram's redirect URL

**Implementation Pattern**:

```python
# Login once at the start
driver = get_driver()
instagram_login(driver, username, password)

# For each profile
driver.get(f"https://www.instagram.com/{handle}/")
bio_link = driver.find_element(By.CSS_SELECTOR, 'a[href*="l.instagram.com"]')
href = bio_link.get_attribute('href')

# Extract actual URL from redirect
parsed = urlparse(href)
query = parse_qs(parsed.query)
actual_url = query['u'][0]  # The real bio URL
```

**Key Features**:

- **Browser automation** with Selenium (NOT API-based)
- **Authenticated session** prevents login walls
- Extracts URLs from Instagram's link shim (`l.instagram.com`)
- **Recursively resolves** landing pages (Linktree, etc.) using `LinkTreeResolver`
- Updates `website` field in customer records
- Rate limited (3s sleep) to avoid blocks

**Excluded Domains (Landing Pages)**:
Linktree, Beacons.ai, Lnk.bio, Campsite.bio, Bio.link, Facebook, Twitter, Threads, etc.

**To run**:

```bash
# Test with 5 targets per account
python extract_instagram_urls_browser.py 5

# Full run (all targets)
python extract_instagram_urls_browser.py
```

**Success Metrics** (from test run):

- ✓ 8+ websites extracted from 5-target test batch
- ✓ Linktree resolution working (`nycfoodpolicy.org` from Linktree)
- ✓ Direct bio links working (`leicestershirecares.co.uk`)
- ✓ No API rate limiting issues

**CRITICAL: LinkTreeResolver Usage**

The `LinkTreeResolver` class resolves landing page URLs (Linktree, Beacons, etc.) to actual website URLs.

**Method**: `resolve_url(url: str) -> Dict[str, List[str]]`

**Returns**: Dictionary with `'website_links'` and `'social_links'` keys

**Correct Usage**:

```python
from link_tree_resolver import LinkTreeResolver

resolver = LinkTreeResolver()
bio_url = "https://linktr.ee/somecompany"

# resolve_url returns a Dict with 'website_links' and 'social_links'
resolved = resolver.resolve_url(bio_url)
website_links = resolved.get('website_links', [])
final_url = website_links[0] if website_links else bio_url
```

**WRONG - Will cause errors**:

```python
# This fails - resolve() method doesn't exist
final_url = resolver.resolve(bio_url)

# This fails - returns Dict not string
final_url = resolver.resolve_url(bio_url)

# This fails - wrong key name
root_domains = resolved.get('root_domains', [])
```

**Always use with error handling**:

```python
try:
    resolved = resolver.resolve_url(bio_url)
    website_links = resolved.get('website_links', [])
    final_url = website_links[0] if website_links else bio_url
except Exception as e:
    final_url = bio_url  # Fallback to original URL
```

### Step 1.8: Deduplicate Files by Resolved Website (CRITICAL - Run BEFORE Enrichment)

**Run AFTER data extraction but BEFORE LinkedIn enrichment**

**Script**: `deduplicate_files.py`

**Purpose**: Merge duplicate files within each account where multiple customers have the same `resolved_website` (e.g., multiple amazon.co.uk files for different email addresses). This prevents wasting API quota on duplicate LinkedIn lookups.

**CRITICAL INSIGHT**: Many customers may have different email addresses at the same company (e.g., `auto-confirm@amazon.co.uk`, `shipment-tracking@amazon.co.uk`, `account-update@amazon.co.uk`). Without deduplication, you'll enrich the same LinkedIn company multiple times, wasting API calls and creating duplicate files.

**What It Does**:

1. Groups files by `resolved_website` within each account
2. Merges duplicates into a single file with the best LinkedIn data
3. Preserves ALL customer IDs in `customer_ids` array
4. Saves detailed metadata for each customer in `customer_metadata`

**Implementation Pattern**:

```python
# Merge multiple customer records pointing to same company
merged_data = {
    # Best LinkedIn enrichment data (most employees, complete info)
    'name': 'Amazon',
    'employees': [...],  # Full employee list
    'about': '...',
    
    # All customer IDs this company represents
    'customer_ids': [3346, 3378, 3347],
    
    # Individual customer metadata
    'customer_metadata': [
        {
            'customer_id': 3346,
            'email': 'auto-confirm@amazon.co.uk',
            'name': 'Amazon'
        },
        {
            'customer_id': 3378,
            'email': 'shipment-tracking@amazon.co.uk',
            'name': 'Amazon'
        }
    ],
    'merged_from_count': 3,
    'merge_timestamp': '2026-01-05 12:51:51'
}
```

**To run**:

```bash
# First pass: deduplicate by exact resolved_website
python deduplicate_files.py

# Second pass: strip subdomains and deduplicate again
python deduplicate_subdomains.py
```

**Subdomain Stripping (Second Pass)**:

After the initial deduplication, run a second pass that strips subdomains to catch additional duplicates:

- `email.anthropic.com` → `anthropic.com`
- `mail.notion.so` → `notion.so`
- `updates.starlingbank.com` → `starlingbank.com`
- `info.scoreapp.com` → `scoreapp.com`

This catches cases where customers have emails at different subdomains of the same company.

**Expected Results**:

- **First pass**: 20-30% reduction (exact domain matches)
- **Second pass**: Additional 3-5% reduction (subdomain matches)
- **Total reduction**: Typically 25-35% fewer files
- Common duplicates: amazon.com, google.com, linkedin.com, stripe.com, slack.com, anthropic.com, notion.so
- Preserves all customer relationships while eliminating redundant enrichments

**Why This Matters**:

- **Saves API quota**: Don't waste Google/DDG searches on duplicates
- **Faster enrichment**: Fewer files to process
- **Cleaner data**: One canonical record per company
- **Preserved relationships**: All customer IDs tracked in merged files

### Step 2: Create Enrichment Scripts

**Script**: `enrich_all_accounts.py`

This master script:

1. Creates individual `enrich_linkedin_XXX.py` for each account
2. Each script uses `LinkedInBatchClient` with indirect navigation
3. Preserves ALL source fields (customer_id, account_id, email, Instagram, etc.)
4. Saves to `linked_in_contacts/account_XXX/`

**To Create Scripts**:

```bash
python enrich_all_accounts.py
# Answer 'n' to just create scripts without running
```

### Step 3: Run Enrichment

**Option A: All Accounts Sequentially**

```bash
python enrich_all_accounts.py
# Answer 'y' to run all (2-4 hours estimated)
```

**Option B: Individual Accounts**

```bash
python enrich_linkedin_191.py > enrichment_191.log 2>&1 &
python enrich_linkedin_172.py > enrichment_172.log 2>&1 &
# etc.
```

**Expected Success Rate**: 74% (based on Account 165 with indirect navigation)

### Step 4: Verify Results

**Check File Counts**:

```bash
ls -la linked_in_contacts/account_191/*.json | wc -l
```

**Verify Data Preservation**:

- All source fields present (email, Instagram, etc.)
- `customer_id` and `account_id` on every record
- Enrichment timestamp added

**Generate Summary**:

```bash
python find_empty_employees.py  # Identify files needing rescrape
```

### Step 5: Email Verification & Merge (CRITICAL)

> [!CAUTION]
> **THIS IS THE ENTIRE POINT** - Always verify emails and merge them back into LinkedIn JSON files. This step is MANDATORY, not optional.

**Purpose**: Verify employee email addresses using holehe-lite and merge verified emails back into LinkedIn JSON files to create complete employee records.

#### 5.1: Run Email Verification

**Script**: `batch_email_validator_smart_rotation.py` (in `holehe_repo/`)

**CRITICAL Requirements**:

- **MUST use holehe-lite** (6 platforms only): `office365,amazon,hubspot,eventbrite,zoho,wordpress`
- **NEVER use** `sites=None` (triggers all 123+ modules, wastes bandwidth)
- **MUST use paid residential proxies** (not free proxy pool)

**To Run**:

```bash
cd /home/nate/.gemini/antigravity/scratch/holehe_repo
python3 -u batch_email_validator_smart_rotation.py > validation_holehe_lite.log 2>&1 &

# Monitor progress
tail -f validation_holehe_lite.log
```

**Expected Results**:

- Verified email files saved to `holehe_repo/results_XXX/`
- Format: `verified_DOMAIN_ID.json`
- Contains: company name, domain, MX provider, verified emails with sources

**Example Output**:

```json
{
  "company": "Stripe",
  "domain": "stripe.com",
  "mx_provider": "google_workspace",
  "verified_emails": [
    {
      "name": "John Doe",
      "email": "john.doe@stripe.com",
      "sites": ["office365", "hubspot"],
      "format": "first.last"
    }
  ]
}
```

#### 5.2: Merge Verified Emails into LinkedIn JSON Files

> [!IMPORTANT]
> **THIS STEP IS MANDATORY** - Without this merge, the email verification is useless. The verified emails MUST be added to the LinkedIn JSON files.

**Script**: `update_emails_all.py` (in `linkedin_enrichment/`)

**What It Does**:

1. Reads verified email files from `holehe_repo/results_XXX/`
2. Matches them to LinkedIn JSON files by filename
3. Updates employee records with verified emails
4. Adds `email_source` field (e.g., "holehe:office365,hubspot")

**To Run**:

```bash
cd /home/nate/.gemini/antigravity/scratch/linkedin_enrichment
python3 update_emails_all.py
```

**Expected Output**:

```
Starting Multi-Account Update...
[151] Updating 1 files...
[151] COMPLETE. Files Updated: 1. Verified Emails: 2
[153] Updating 77 files...
[153] COMPLETE. Files Updated: 77. Verified Emails: 199
...
All updates finished.
```

**Verification**:

```bash
# Check that LinkedIn JSON files now have emails
cd linked_in_contacts/account_165
grep -l '"email".*@' *.json | wc -l  # Should show files with emails
```

**After Merge, Employee Records Look Like**:

```json
{
  "name": "John Doe",
  "title": "Software Engineer",
  "email": "john.doe@stripe.com",
  "email_source": "holehe:office365,hubspot"
}
```

#### 5.3: Summary Statistics

**Account 142** (completed):

- Files updated: 74
- Verified emails: 159

**Accounts 151, 153, 159, 164, 165, 172, 191** (completed):

- Files updated: 264
- Verified emails: 700

**Total Across All Accounts**:

- **338 LinkedIn JSON files updated**
- **859 employee emails verified and merged**

### Common Issues & Solutions

**Issue**: `column upu.url does not exist`

- **Solution**: Use `upu.username` instead

**Issue**: `TypeError: '<' not supported between instances of 'str' and 'NoneType'`

- **Solution**: Filter None platforms: `all_platforms = {p for p in all_platforms if p is not None}`

**Issue**: Low success rate on enrichment

- **Solution**: Ensure using indirect navigation (Google search), not direct navigation

**Issue**: Missing platform data

- **Solution**: Check that platform query uses `ANY(%s)` with customer_ids array

### Multi-Account Results (Jan 2026)

Successfully extracted and prepared 8 accounts for enrichment:

| Account | Customers | Website | Email | Instagram | LinkedIn |
|---------|-----------|---------|-------|-----------|----------|
| 191 | 83 | 18 | 2 | 83 | 2 |
| 172 | 146 | 54 | 84 | 51 | 12 |
| 170 | 20 | 3 | 0 | 13 | 0 |
| 164 | 538 | 86 | 308 | 238 | 11 |
| 159 | 309 | 116 | 119 | 217 | 35 |
| 153 | 315 | 282 | 313 | 103 | 99 |
| 151 | 10 | 2 | 10 | 3 | 0 |
| 142 | 207 | 22 | 206 | 9 | 12 |

**Total**: 1,628 customers across 8 accounts
**Platforms captured**: Instagram, LinkedIn, Facebook, X, YouTube, TikTok, Pinterest, Gmail, Apple
