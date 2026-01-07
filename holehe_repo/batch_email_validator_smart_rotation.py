import json
import subprocess
import os
import random
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

# Configuration
ACCOUNTS = [151, 153, 159, 164, 165, 170, 172, 191]

# HOLEHE-LITE: Only these 6 platforms (NEVER use sites=None)
HOLEHE_LITE_SITES = "office365,amazon,hubspot,eventbrite,zoho,wordpress"
BASE_INPUT_DIR = "/home/nate/.gemini/antigravity/scratch/linked_in_contacts"
BASE_RESULTS_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"
HOLEHE_REPO_DIR = "/home/nate/.gemini/antigravity/scratch/holehe_repo"

# Paid Residential Proxy Config
PROXY_USERNAME = "q17m6i5afhf8iao"
PROXY_PASSWORD = "eri4eebq4ccg52q"
PROXY_HOST = "rp.scrapegw.com:6060"

def get_proxy_with_session(session_id):
    """
    Generate proxy URL with session ID for sticky sessions.
    Each unique session_id gets a different IP from the residential pool.
    """
    proxy_auth = f"{PROXY_USERNAME}-session-{session_id}:{PROXY_PASSWORD}@{PROXY_HOST}"
    return f"http://{proxy_auth}"

def detect_rate_limit_or_block(output, stderr):
    """
    Detect if holehe output indicates rate limiting or blocking.
    Returns True if we should rotate proxy.
    BE SPECIFIC - don't trigger on normal holehe output!
    """
    # Check stderr for connection/HTTP errors
    stderr_lower = stderr.lower()
    if any(indicator in stderr_lower for indicator in [
        "connection refused",
        "connection reset",
        "connection timed out",
        "read timed out",
        "max retries exceeded"
    ]):
        return True
    
    # Check for HTTP error codes in output
    combined = (output + stderr).lower()
    if any(code in combined for code in ["429", "403 forbidden", "captcha required"]):
        return True
    
    # DO NOT trigger on normal holehe messages like "No hit" or status updates
    return False

def get_mx_provider(domain):
    try:
        result = subprocess.run(["dig", "MX", domain, "+short"], capture_output=True, text=True)
        mx_output = result.stdout.lower().strip()
        if not mx_output:
            return "not_set_up", "none"
        if "google" in mx_output:
            return "google", "google_workspace"
        if "outlook" in mx_output or "protection.outlook.com" in mx_output:
            return "office365", "microsoft_office_365"
        return "other", mx_output.split("\n")[0].split()[-1]
    except:
        return "check_failed", "error"

def get_permutations_dict(full_name, domain):
    parts = full_name.lower().split()
    if len(parts) < 1: return {}
    
    first = "".join(c for c in parts[0] if c.isalnum())
    last = "".join(c for c in parts[-1] if c.isalnum()) if len(parts) > 1 else ""
    
    if not first: return {}
    f = first[0]
    l = last[0] if last else ""
    
    perms = {"first": f"{first}@{domain}"}
    if last:
        perms.update({
            "first.last": f"{first}.{last}@{domain}",
            "f_last": f"{first}_{last}@{domain}",
            "f.last": f"{f}.{last}@{domain}",
            "first_l": f"{first}{l}@{domain}",
            "firstlast": f"{first}{last}@{domain}",
        })
    return perms

class ProxyRotator:
    """Manages proxy rotation with rate-limit detection"""
    def __init__(self, account_id):
        self.account_id = account_id
        self.current_session = random.randint(10000, 99999)
        self.rotation_count = 0
        self.consecutive_errors = 0
        
    def get_proxy(self):
        return get_proxy_with_session(self.current_session)
    
    def rotate(self, reason="manual"):
        """Rotate to a new proxy session"""
        old_session = self.current_session
        self.current_session = random.randint(10000, 99999)
        self.rotation_count += 1
        print(f"  [{self.account_id}] 🔄 Proxy rotated (#{self.rotation_count}): session {old_session} -> {self.current_session} ({reason})")
        time.sleep(1)  # Brief pause after rotation
        
    def check_and_rotate_if_needed(self, stdout, stderr):
        """Check output for rate limiting and rotate if detected"""
        if detect_rate_limit_or_block(stdout, stderr):
            self.consecutive_errors += 1
            if self.consecutive_errors >= 3:  # Rotate after 3 consecutive errors (more conservative)
                self.rotate(reason="rate_limit_detected")
                self.consecutive_errors = 0
                return True
        else:
            self.consecutive_errors = 0  # Reset on success
        return False

def run_holehe(email, sites, proxy_rotator):
    """Run holehe with proxy rotation support"""
    max_retries = 3
    
    for attempt in range(max_retries):
        proxy = proxy_rotator.get_proxy()
        env = os.environ.copy()
        env["HOLEHE_PROXY"] = proxy
        
        cmd = ["./venv/bin/python3", "-c", "import holehe.core; holehe.core.main()", 
               "--no-color", "--no-clear", "--only-used", "--stop-on-first-hit"]
        if sites: 
            cmd.extend(["--sites", sites])
        cmd.append(email)
        
        try:
            result = subprocess.run(cmd, env=env, capture_output=True, text=True, 
                                   cwd=HOLEHE_REPO_DIR, timeout=30)
            
            # Check for rate limiting (pass stdout and stderr separately)
            if proxy_rotator.check_and_rotate_if_needed(result.stdout, result.stderr):
                if attempt < max_retries - 1:
                    continue  # Retry with new proxy
            
            # Parse results
            found = []
            for line in result.stdout.splitlines():
                if line.startswith("[+]") and "Email used" not in line:
                    found.append(line.replace("[+] ", "").strip())
            return found
            
        except subprocess.TimeoutExpired:
            print(f"  Timeout on attempt {attempt + 1}, rotating proxy...")
            proxy_rotator.rotate(reason="timeout")
            if attempt < max_retries - 1:
                continue
        except Exception as e:
            print(f"  Error on attempt {attempt + 1}: {e}")
            if attempt < max_retries - 1:
                proxy_rotator.rotate(reason="error")
                continue
    
    return []

def process_file_logic(file_path, overall_successful_formats, proxy_rotator):
    try:
        with open(file_path, "r") as f: 
            data = json.load(f)
    except: 
        return None
    
    domain_raw = data.get("resolved_website") or data.get("website", "")
    if not domain_raw: return None
    domain = domain_raw.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0].strip()
    if not domain or not data.get("employees"): return None
    
    provider_status, provider_name = get_mx_provider(domain)
    
    # Parent domain fallback
    if provider_status == "not_set_up" or (provider_status == "other" and domain.count('.') > 1):
        parts = domain.split('.')
        parent_domain = ".".join(parts[1:])
        p_status, p_name = get_mx_provider(parent_domain)
        
        if p_status in ["google", "office365"]:
            domain, provider_status, provider_name = parent_domain, p_status, p_name
        elif provider_status == "not_set_up" and p_status != "not_set_up":
            domain, provider_status, provider_name = parent_domain, p_status, p_name

    if provider_status == "not_set_up": 
        return None

    provider = provider_status if provider_status in ["google", "office365"] else None
    results = []
    
    employees = data.get("employees", [])
    for emp in employees:
        name = emp.get("name")
        if not name: continue
        
        perms_dict = get_permutations_dict(name, domain)
        if not perms_dict: continue
        
        prioritized = [k for k in overall_successful_formats if k in perms_dict]
        others = [k for k in perms_dict if k not in prioritized]
        
        hit = None
        for fmt in prioritized + others:
            email = perms_dict[fmt]
            found = []
            
            # HOLEHE-LITE: Check only the 6 approved platforms
            # NEVER use sites=None (triggers all 123+ modules including Instagram)
            if provider == "office365":
                # Try Office365 first if MX indicates Microsoft
                found = run_holehe(email, "office365", proxy_rotator)
            
            if not found:
                # Check all holehe-lite platforms (6 total)
                found = run_holehe(email, HOLEHE_LITE_SITES, proxy_rotator)
            
            if found:
                hit = {"name": name, "email": email, "sites": found, "format": fmt}
                if fmt in overall_successful_formats: 
                    overall_successful_formats.remove(fmt)
                overall_successful_formats.insert(0, fmt)
                break
        
        if hit: 
            results.append(hit)

    if not results: 
        return None
    
    return {
        "company": data.get("name"),
        "domain": domain,
        "mx_provider": provider_name,
        "verified_emails": results
    }

def process_account(account_id):
    """Process account with intelligent proxy rotation"""
    print(f"\n{'='*60}")
    print(f"[{account_id}] Starting processing")
    print(f"{'='*60}")
    
    # Initialize proxy rotator for this account
    proxy_rotator = ProxyRotator(account_id)
    print(f"[{account_id}] Initialized proxy session: {proxy_rotator.current_session}")
    
    input_dir = Path(BASE_INPUT_DIR) / f"account_{account_id}"
    results_dir = Path(BASE_RESULTS_DIR) / f"results_{account_id}"
    os.makedirs(results_dir, exist_ok=True)
    
    if not input_dir.exists():
        print(f"[{account_id}] ✗ Input dir not found")
        return
        
    files = list(input_dir.glob("*.json"))
    print(f"[{account_id}] Found {len(files)} files")
    
    overall_formats = ["first", "first.last", "f.last"]
    processed_count = 0
    skipped_count = 0
    
    for i, f in enumerate(files, 1):
        out_file = results_dir / f"verified_{f.name}"
        if out_file.exists():
            skipped_count += 1
            continue
        
        if i % 10 == 0:
            print(f"[{account_id}] Progress: {i}/{len(files)} files ({proxy_rotator.rotation_count} rotations)")
            
        res = process_file_logic(f, overall_formats, proxy_rotator)
        if res:
            with open(out_file, "w") as j: 
                json.dump(res, j, indent=2)
        processed_count += 1
    
    print(f"\n[{account_id}] ✓ COMPLETE")
    print(f"  - Processed: {processed_count} new files")
    print(f"  - Skipped: {skipped_count} existing files")
    print(f"  - Proxy rotations: {proxy_rotator.rotation_count}")
    
    # Generate summary
    all_res = []
    for r in results_dir.glob("verified_*.json"):
        try:
            with open(r) as j: 
                all_res.append(json.load(j))
        except: 
            pass
        
    with open(results_dir / f"final_report_{account_id}.json", "w") as rf:
        json.dump(all_res, rf, indent=2)

def main():
    print("="*60)
    print("PARALLEL EMAIL VERIFICATION")
    print("WITH INTELLIGENT PROXY ROTATION")
    print("="*60)
    print(f"\nAccounts to process: {ACCOUNTS}")
    print(f"Proxy: {PROXY_HOST}")
    print("\nEach account gets its own proxy session with auto-rotation")
    print("on rate-limit detection\n")
    
    with ProcessPoolExecutor(max_workers=len(ACCOUNTS)) as executor:
        futures = {executor.submit(process_account, acc): acc for acc in ACCOUNTS}
        
        for future in as_completed(futures):
            acc = futures[future]
            try:
                future.result()
            except Exception as e:
                print(f"\n[{acc}] ✗ FAILED: {e}")
    
    print("\n" + "="*60)
    print("ALL ACCOUNTS COMPLETE")
    print("="*60)

if __name__ == "__main__":
    main()
