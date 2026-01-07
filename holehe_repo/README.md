# Holehe LITE

**Holehe LITE** is a customized, high-performance version of the [Holehe](https://github.com/megadose/holehe) OSINT tool. It is engineered to rapidly verify if an email address is registered on a specific set of high-probabilty platforms, avoiding the overhead of checking hundreds of obscure sites.

## 🚀 Key Features

* **Targeted Scanning**: Checks only the top 6 most valuable domains for business intelligence:
  * Office365
  * Amazon
  * Hubspot
  * Eventbrite
  * Zoho
  * Wordpress
* **High Speed**: Scans complete in < 2 seconds per email (vs 30s+ for the full tool).
* **Proxy Support**: Integrated SOCKS5 proxy support to bypass rate limits and IP blocking.
* **Batch Processing**: Includes a batch script to process lists of emails efficiently.

## 🛠️ Technology Stack

* **Python 3**: Core logic.
* **Trio**: Asynchronous I/O for concurrent checks.
* **Httpx**: Modern, async HTTP client with HTTP/2 support.
* **SOCKS5**: Proxy protocol for anonymity and bypassing WAFs.
* **Aiohttp**: Used for rapid proxy validation and fetching.

## 📦 Installation

1. Clone the repository:

    ```bash
    git clone https://github.com/pnutnam/holehe_LITE.git
    cd holehe_LITE
    ```

2. Install dependencies:

    ```bash
    pip install -r requirements.txt
    ```

    *(Note: You may need to create a virtual environment first)*

3. (Optional) Fetch proxies:

    ```bash
    python3 proxy_manager_v2.py
    ```

    This will generate `working_proxies.txt`.

## 💻 Usage

### Single Email Scan

```bash
python3 -c "import holehe.core; holehe.core.main()" target@example.com
```

### Batch Scan

Edit `batch_run.py` to include your list of emails, then run:

```bash
python3 batch_run.py
```

## 📊 Evidence of Functionality

**Speed Test:**
Scanning `test@example.com` against the 6 core domains:

```
**********************
   test@example.com
**********************
[+] amazon.com
[+] eventbrite.com
[x] hubspot.com
[+] office365.com
[-] wordpress.com
[x] zoho.com

6 websites checked in 1.61 seconds
```

**Batch Verification Results:**
Successfully identified registered accounts for 10 out of 25 test emails:

| Email | Verified On |
| :--- | :--- |
| `fred_glaeser@vectormarketing.com` | Office365 |
| `george@gosafeguard.com` | Amazon, Office365 |
| `holly@h2msolutions.com` | Eventbrite, Zoho |
| `james@astoriamediagroup.com` | Amazon, Eventbrite, Office365 |
| `justin@astoriamediagroup.com` | Eventbrite, Office365, Wordpress |
| `katrina@foxmarketingcompany.com` | Office365 |
| `kenpiddington@reladyne.com` | Office365 |
| `scottcrenshaw@gosafeguard.com` | Office365 |
| `steve.phillips@reladyne.com` | Office365 |

## ⚠️ Notes

* **Rate Limiting**: `[x]` indicates the service has rate-limited your IP. Use the proxy feature `proxy_manager_v2.py` to mitigate this.
* **Office365**: Microsoft's autodiscover endpoint is sensitive to data center IPs. Results are most accurate when running from residential IPs or high-quality residential proxies.
