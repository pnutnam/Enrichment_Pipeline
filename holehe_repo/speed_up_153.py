import json
import subprocess
import os
import random
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

# Configuration
ACCOUNT_ID = 153
MAX_WORKERS = 10 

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
    proxy_auth = f"{PROXY_USERNAME}-session-{session_id}:{PROXY_PASSWORD}@{PROXY_HOST}"
    return f"http://{proxy_auth}"

def detect_rate_limit_or_block(output, stderr):
    stderr_lower = stderr.lower()
    if any(indicator in stderr_lower for indicator in [
        "connection refused", "connection reset", "connection timed out", "read timed out", "max retries exceeded"
    ]): return True
    combined = (output + stderr).lower()
    if any(code in combined for code in ["429", "403 forbidden", "captcha required"]): return True
    return False

def get_mx_provider(domain):
    try:
        result = subprocess.run(["dig", "MX", domain, "+short"], capture_output=True, text=True)
        mx_output = result.stdout.lower().strip()
        if not mx_output: return "not_set_up", "none"
        if "google" in mx_output: return "google", "google_workspace"
        if "outlook" in mx_output or "protection.outlook.com" in mx_output: return "office365", "microsoft_office_365"
        return "other", mx_output.split("\n")[0].split()[-1]
    except: return "check_failed", "error"

def get_permutations_dict(full_name, domain):
    parts = full_name.lower().split()
    if len(parts) < 1: return {}
    first = "".join(c for c in parts[0] if c.isalnum())
    last = "".join(c for c in parts[-1] if c.isalnum()) if len(parts) > 1 else ""
    if not first: return {}
    f = first[0]
    perms = {"first": f"{first}@{domain}"}
    if last:
        perms.update({
            "first.last": f"{first}.{last}@{domain}",
            "f_last": f"{first}_{last}@{domain}",
            "f.last": f"{f}.{last}@{domain}",
            "first_l": f"{first}{last[0]}@{domain}",
            "firstlast": f"{first}{last}@{domain}",
        })
    return perms

class ProxyRotator:
    def __init__(self, worker_id):
        self.worker_id = worker_id
        self.current_session = random.randint(10000, 99999)
        self.rotation_count = 0
        self.consecutive_errors = 0
    def get_proxy(self):
        return get_proxy_with_session(self.current_session)
    def rotate(self, reason="manual"):
        self.current_session = random.randint(10000, 99999)
        self.rotation_count += 1
        print(f"  [Worker {self.worker_id}] 🔄 Proxy rotated (#{self.rotation_count}) due to {reason}")
    def check_and_rotate_if_needed(self, stdout, stderr):
        if detect_rate_limit_or_block(stdout, stderr):
            self.consecutive_errors += 1
            if self.consecutive_errors >= 3:
                self.rotate(reason="rate_limit")
                self.consecutive_errors = 0
                return True
        else: self.consecutive_errors = 0
        return False

def run_holehe(email, sites, proxy_rotator):
    for attempt in range(3):
        proxy = proxy_rotator.get_proxy()
        env = os.environ.copy()
        env["HOLEHE_PROXY"] = proxy
        cmd = ["./venv/bin/python3", "-c", "import holehe.core; holehe.core.main()", 
               "--no-color", "--no-clear", "--only-used", "--stop-on-first-hit"]
        if sites: cmd.extend(["--sites", sites])
        cmd.append(email)
        try:
            result = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=HOLEHE_REPO_DIR, timeout=30)
            if proxy_rotator.check_and_rotate_if_needed(result.stdout, result.stderr): continue
            found = [line.replace("[+] ", "").strip() for line in result.stdout.splitlines() if line.startswith("[+]") and "Email used" not in line]
            return found
        except subprocess.TimeoutExpired:
            proxy_rotator.rotate(reason="timeout")
            continue
        except Exception:
            proxy_rotator.rotate(reason="error")
            continue
    return []

def process_single_file(file_path, worker_id):
    try:
        with open(file_path, "r") as f: data = json.load(f)
    except: return f"Error reading {file_path.name}"
    
    domain_raw = data.get("resolved_website") or data.get("website", "")
    if not domain_raw: return f"Skipped {file_path.name}: No website"
    domain = domain_raw.replace("https://", "").replace("http://", "").replace("www.", "").split("/")[0].strip()
    employees = data.get("employees", [])
    if not domain or not employees: return f"Skipped {file_path.name}: No domain or employees"
    
    proxy_rotator = ProxyRotator(worker_id)
    provider_status, provider_name = get_mx_provider(domain)
    provider = provider_status if provider_status in ["google", "office365"] else None
    
    results = []
    formats = ["first", "first.last", "f.last", "f_last", "f.last", "first_l", "firstlast"]
    
    for emp in employees:
        name = emp.get("name")
        if not name: continue
        perms = get_permutations_dict(name, domain)
        for fmt in formats:
            if fmt not in perms: continue
            email = perms[fmt]
            found = run_holehe(email, "office365", proxy_rotator) if provider == "office365" else []
            if not found: found = run_holehe(email, HOLEHE_LITE_SITES, proxy_rotator)
            if found:
                results.append({"name": name, "email": email, "sites": found, "format": fmt})
                break
    
    if results:
        out_path = Path(BASE_RESULTS_DIR) / f"results_{ACCOUNT_ID}" / f"verified_{file_path.name}"
        os.makedirs(out_path.parent, exist_ok=True)
        with open(out_path, "w") as j: json.dump({"company": data.get("name"), "domain": domain, "mx_provider": provider_name, "verified_emails": results}, j, indent=2)
        return f"✓ Verified {len(results)} emails for {domain}"
    return f"x No hits for {domain}"

def main():
    input_dir = Path(BASE_INPUT_DIR) / f"account_{ACCOUNT_ID}"
    results_dir = Path(BASE_RESULTS_DIR) / f"results_{ACCOUNT_ID}"
    os.makedirs(results_dir, exist_ok=True)
    
    remaining = [f for f in input_dir.glob("*.json") if not (results_dir / f"verified_{f.name}").exists()]
    print(f"Speeding up Account {ACCOUNT_ID}: {len(remaining)} files remaining")
    
    with ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_single_file, f, i % MAX_WORKERS): f for i, f in enumerate(remaining)}
        for future in as_completed(futures): print(future.result())

if __name__ == "__main__":
    main()
